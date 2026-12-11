"""
Python Quest — a classroom coding game.

The main experience is a four-mission, Python-only workspace at `/`.  It uses
an IDE-style editor, a real output console, and a progression from functions to
general algorithms to debugging and exploration.  Bot Rally at `/arena` tests
one program on five tracks.  Light Cycles at `/cycles` is a battle royale where
every student's steer() function rides against the class (cycles.py).  Strange
Planet at `/planet` is a rover in zones that each hide a physics rule
(planet.py). Cake Shop at `/cake` bakes cakes for customers with Python:
dictionaries, lists, if/elif and functions, with a class shop window (cake.py).
Pixel Pals at `/pixel` is draw a pal, code it, and hang out together (pixel.py).  The original maze ladders remain at `/classic` as optional drills.

Students connect from their browsers to your laptop and drive a little
character through a maze by typing Python:

    move()          move forward one square
    move(3)         move forward 3 squares
    turn_left()     rotate left
    turn_right()    rotate right
    turn_around()   spin 180 degrees

for loops work too, and the leaderboard rewards SHORT solutions, so:

    for i in range(4):
        move()
        turn_right()

while loops and if statements work as well, using these yes/no "sensors":

    wall_ahead()    is there a wall right in front of me?
    can_move()      is the way ahead clear?
    at_goal()       am I standing on the exit?

    while not wall_ahead():
        move()

Variables, whole-number math, and your own functions work too, so clever
short solutions can appear:

    steps = 3
    move(steps * 2)

    def zigzag():
        move()
        turn_right()

    for i in range(4):
        zigzag()

There's also a C++ mode — students flip a toggle in their browser and write
the same maze commands in real C++ syntax instead:

    for (int i = 0; i < 4; i++) {
        move();
        turn_right();
    }

Braces, semicolons, int/bool variables, void functions, && || !, if/else,
while, break/continue all work. Scoring counts characters rather than lines
(whitespace and comments are free), so Python and C++ solutions golf fairly
against each other — a C++ one-liner wins nothing on line count alone.

World 5 turns the lights off. Its mazes arrive blank and a student only ever
sees the squares their character has walked past — the server never sends the
rest, so there's no map on the page to read, screenshot, or paste into a chatbot
for an answer. The only way through is to write code that explores in the dark,
look at what it uncovered (it stays uncovered), and plan the route from that.

It stays safe by interpreting a whitelist of the parse tree ourselves — no
imports, attribute access, or builtins — so students never run real Python on
your laptop, only these commands.

The leaderboard and everyone's progress are saved to scores.json, so kids
can close the tab and pick up where they left off another day.

Run it:   python3 server.py
Then tell students the URL it prints (e.g. http://192.168.1.42:8000).

Teacher pages:
    /leaderboard    big live scoreboard to project
    /admin          reset scores, jump everyone to a maze (needs the key)

No installing anything — this uses only the Python standard library.
"""

import ast
import copy
import functools
import json
import math
import os
import random
import re
import shutil
import socket
import tempfile
import threading
import time
import gzip
import hashlib
import unicodedata
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

import cake
import cycles
import pixel
import pixel_bolt
import pixel_bugs
import pixel_postcards
import pixel_tickets
import pixel_codebar
import pixel_extras
import pixel_petschool
import pixel_magic
import pixel_island
import pixel_grasp
import pixel_items
import pixel_power
import pixel_prop
import pixel_arcade
import arcade_ai
import planet
import planet_farm
import planet_predict
import planet_team

PORT = int(os.environ.get("MAZE_PORT", "8000"))

# Where the leaderboard and everyone's progress is saved, so it survives a
# restart and kids can keep playing day to day.
# Only a server that's really running uses scores.json. When the tests or tools import this
# file, saves go to a throwaway folder, so made-up students never land on the real ones.
if __name__ == "__main__":
    _save_folder = os.path.dirname(os.path.abspath(__file__))
else:
    _throwaway = tempfile.TemporaryDirectory()
    _save_folder = _throwaway.name
STATE_FILE = os.environ.get("MAZE_STATE_FILE", os.path.join(_save_folder, "scores.json"))
# Placeholder character score for levels solved before scoring counted
# characters — higher than any real solution, so re-running always beats it.
LEGACY_CHARS = 400

# ---------------------------------------------------------------------------
# Mazes.  '#' = wall, '.' = open, 'S' = start, 'G' = goal (the exit).
# Characters start on S facing right (East). Add or edit mazes freely —
# just keep every row the same width and make sure a path S -> G exists.
#
# Mazes are grouped into WORLDS (see below). Each world is its own ladder of
# levels with its own progress, so a class can start fresh in a new world
# without losing what they did in an old one.
# ---------------------------------------------------------------------------
WORLD1_MAZES = [
    # 1 — straight shot. Discover move(10) instead of ten move()s.
    [
        "#############",
        "#S.........G#",
        "#############",
    ],
    # 2 — one corner. move(n), turn, move(n).
    [
        "#########",
        "#S......#",
        "#######.#",
        "#######.#",
        "#######.#",
        "#######G#",
        "#########",
    ],
    # 3 — staircase. A repeating step: your first for-loop.
    [
        "########",
        "#S.#####",
        "##..####",
        "###..###",
        "####..##",
        "#####.G#",
        "########",
    ],
    # 4 — snake. Each row-and-turn repeats; loop it.
    [
        "###########",
        "#S........#",
        "#########.#",
        "#.........#",
        "#.#########",
        "#.........#",
        "#########.#",
        "#G........#",
        "###########",
    ],
    # 5 — vertical comb. Same idea, turned sideways.
    [
        "#########",
        "#S#...#G#",
        "#.#.#.#.#",
        "#.#.#.#.#",
        "#.#.#.#.#",
        "#.#.#.#.#",
        "#.#.#.#.#",
        "#...#...#",
        "#########",
    ],
    # 6 — the big snake. Straight-line it and you'll type forever;
    #     a loop solves it in a handful of lines. Optimization finale.
    [
        "#############",
        "#S..........#",
        "###########.#",
        "#...........#",
        "#.###########",
        "#...........#",
        "###########.#",
        "#...........#",
        "#.###########",
        "#...........#",
        "###########.#",
        "#G..........#",
        "#############",
    ],
    # 7 — small spiral. Counting each arm is a pain; instead walk until a
    #     wall, turn, and repeat. Your first while-loop with a sensor:
    #         while not at_goal():
    #             while not wall_ahead():
    #                 move()
    #             turn_right()
    [
        "#########",
        "#S......#",
        "#######.#",
        "#.....#.#",
        "#.###.#.#",
        "#.#G..#.#",
        "#.#####.#",
        "#.......#",
        "#########",
    ],
    # 8 — dead ends! Now there are wrong turns. Counting won't help; you have
    #     to feel your way with the left-hand rule — keep your left hand on the
    #     wall and you'll always find the exit:
    #         while not at_goal():
    #             turn_left()
    #             while wall_ahead():
    #                 turn_right()
    #             move()
    [
        "#########",
        "#S....#.#",
        "#####.#.#",
        "#.....#.#",
        "#.#####.#",
        "#.#.....#",
        "#.###.#.#",
        "#.....#G#",
        "#########",
    ],
    # 9 — the grand labyrinth. Same left-hand rule, far more dead ends. The
    #     handful of lines that solved maze 8 walks the whole thing.
    [
        "#############",
        "#S....#.....#",
        "#####.#####.#",
        "#.....#...#.#",
        "#.#####.#.#.#",
        "#.#.....#...#",
        "#.###.#####.#",
        "#...#.#.#...#",
        "###.#.#.#.###",
        "#.....#....G#",
        "#############",
    ],
    # 10 — battlements. One "tooth" repeats over and over — up, across, down,
    #      across. Teach the character the tooth once, then loop it:
    #          def tooth():
    #              turn_left();  move(2)
    #              turn_right(); move(2)
    #              turn_right(); move(2)
    #              turn_left();  move(2)
    #          for i in range(3):
    #              tooth()
    [
        "###############",
        "#...#...#...###",
        "#.#.#.#.#.#.###",
        "#S#...#...#..G#",
        "###############",
    ],
    # 11 — the mirror spiral. Just like maze 7, but it winds the other way, so
    #      turn_left() where you used to turn_right().
    [
        "###########",
        "#.........#",
        "#.#######.#",
        "#.#.....#.#",
        "#.#.###.#.#",
        "#.#..G#.#.#",
        "#.#####.#.#",
        "#.......#.#",
        "#########.#",
        "#S........#",
        "###########",
    ],
    # 12 — a proper maze. More forks than maze 9 — the left-hand rule still
    #      carries you through every one.
    [
        "###########",
        "#S..#.....#",
        "###.###.#.#",
        "#.#.#...#.#",
        "#.#.#.###.#",
        "#...#.#.#.#",
        "#.###.#.#.#",
        "#...#.#.#.#",
        "###.#.#.#.#",
        "#.....#..G#",
        "###########",
    ],
    # 13 — the grand finale. The biggest labyrinth yet; the same wall-following
    #      lines that beat maze 8 walk this whole thing to the exit.
    [
        "#############",
        "#S....#.#...#",
        "#####.#.#.#.#",
        "#.....#...#.#",
        "#.#####.###.#",
        "#.#.......#.#",
        "#.###.#####.#",
        "#...#.#...#.#",
        "###.###.#.#.#",
        "#.#.#...#...#",
        "#.#.#.#####.#",
        "#.....#....G#",
        "#############",
    ],
]

# ---------------------------------------------------------------------------
# World 2 — The Deep Labyrinth.  Same commands, bigger and twistier: the early
# levels are longer versions of the World 1 patterns (corridor, staircase,
# comb, spiral) so a beginner can still start here, then it turns into real
# dead-end labyrinths that only wall-following solves.
# ---------------------------------------------------------------------------
WORLD2_MAZES = [
    # 1 — long U corridor. move(n), turn, move(n) — a gentle warm-up.
    [
        "#############",
        "#S..........#",
        "###########.#",
        "#G..........#",
        "#############",
    ],
    # 2 — long staircase. One step repeats six times: a for-loop.
    [
        "############",
        "#S.#########",
        "##..########",
        "###..#######",
        "####..######",
        "#####..#####",
        "######..####",
        "#######...G#",
        "############",
    ],
    # 3 — the comb. Up-across-down repeats; loop it, or write a def.
    [
        "#############",
        "#S#...#...#G#",
        "#.#.#.#.#.#.#",
        "#.#.#.#.#.#.#",
        "#.#.#.#.#.#.#",
        "#.#.#.#.#.#.#",
        "#...#...#...#",
        "#############",
    ],
    # 4 — the great spiral. Counting each arm is misery; walk until a wall,
    #     turn, repeat:
    #         while not at_goal():
    #             while not wall_ahead():
    #                 move()
    #             turn_right()
    [
        "#############",
        "#S..........#",
        "###########.#",
        "#.........#.#",
        "#.#######.#.#",
        "#.#.....#.#.#",
        "#.#.###.#.#.#",
        "#.#.#G..#.#.#",
        "#.#.#####.#.#",
        "#.#.......#.#",
        "#.#########.#",
        "#...........#",
        "#############",
    ],
    # 5 — the wide comb. Uneven teeth, so counting breaks down — the
    #     wall-following loop from maze 4 walks it without changes.
    [
        "#################",
        "#S..#...#...#...#",
        "###.#.#.#.#.#.#.#",
        "#...#.#.#.#.#.#.#",
        "#.###.#.#.#.#.#.#",
        "#.....#...#...#G#",
        "#################",
    ],
    # 6 — the big staircase. Two across, two down, five times over. Teach the
    #     character one step with def, then loop it.
    [
        "#############",
        "#S..#########",
        "###.#########",
        "###...#######",
        "#####.#######",
        "#####...#####",
        "#######.#####",
        "#######...###",
        "#########.###",
        "#########...#",
        "###########.#",
        "###########G#",
        "#############",
    ],
    # 7 — the long snake. Straight-lining this takes forever; a loop does it
    #     in a handful of lines.
    [
        "###############",
        "#S............#",
        "#############.#",
        "#.............#",
        "#.#############",
        "#.............#",
        "#############.#",
        "#.............#",
        "#.#############",
        "#.............#",
        "#############.#",
        "#G............#",
        "###############",
    ],
    # 8 — the mirror spiral. Winds the other way, so turn_left() where maze 4
    #     used turn_right(). You start facing a wall — turn first.
    [
        "###############",
        "#S#...........#",
        "#.#.#########.#",
        "#.#.#.......#.#",
        "#.#.#.#####.#.#",
        "#.#.#.#...#.#.#",
        "#.#.#.#.#.#.#.#",
        "#.#.#.#G#.#.#.#",
        "#.#.#.###.#.#.#",
        "#.#.#.....#.#.#",
        "#.#.#######.#.#",
        "#.#.........#.#",
        "#.###########.#",
        "#.............#",
        "###############",
    ],
    # 9 — first true labyrinth. Dead ends everywhere, so counting is hopeless.
    #     Keep your left hand on the wall and you always find the exit:
    #         while not at_goal():
    #             turn_left()
    #             while wall_ahead():
    #                 turn_right()
    #             move()
    [
        "###########",
        "#S#.......#",
        "#.#.###.###",
        "#.#...#...#",
        "#.###.###.#",
        "#...#...#.#",
        "###.#.###.#",
        "#...#.#...#",
        "#.#####.#.#",
        "#.......#G#",
        "###########",
    ],
    # 10 — wider labyrinth. The same left-hand lines from maze 9 walk it.
    [
        "#############",
        "#S#...#.....#",
        "#.#.#.#.#.###",
        "#.#.#.#.#...#",
        "#.#.###.###.#",
        "#.#.......#.#",
        "#.#.#######.#",
        "#.#.#...#...#",
        "#.###.#.#.#.#",
        "#.....#...#G#",
        "#############",
    ],
    # 11 — taller labyrinth. Try to shorten yesterday's solution instead of
    #      rewriting it.
    [
        "#############",
        "#S..#.......#",
        "###.###.###.#",
        "#.#.#...#.#.#",
        "#.#.#.###.#.#",
        "#...#.#.....#",
        "#.###.#######",
        "#.#...#.....#",
        "#.#.###.###.#",
        "#.#.....#...#",
        "#.#######.#.#",
        "#.........#G#",
        "#############",
    ],
    # 12 — long corridors, more forks.
    [
        "###############",
        "#S#...........#",
        "#.#.###.#######",
        "#.#.#.#.......#",
        "#.#.#.#######.#",
        "#.#.#.....#...#",
        "#.#.###.#.#.###",
        "#.#.....#.#...#",
        "#.#######.###.#",
        "#.#...#...#...#",
        "#.#.#.#####.#.#",
        "#...#.......#G#",
        "###############",
    ],
    # 13 — the deep labyrinth.
    [
        "###############",
        "#S#.......#...#",
        "#.#.###.###.#.#",
        "#.#...#.#...#.#",
        "#.#.#.###.###.#",
        "#.#.#...#.#...#",
        "#.#.###.#.#.#.#",
        "#.#...#...#.#.#",
        "#.###.#####.###",
        "#.#...#...#...#",
        "#.###.#.#.###.#",
        "#...#...#.#...#",
        "###.#######.#.#",
        "#...........#G#",
        "###############",
    ],
    # 14 — the grand finale. The biggest labyrinth in the game; the same few
    #      wall-following lines walk the whole thing to the exit.
    [
        "#################",
        "#S#.............#",
        "#.#.#######.###.#",
        "#.#...#...#...#.#",
        "#.###.#.#.#####.#",
        "#...#.#.#.....#.#",
        "###.#.#.#####.#.#",
        "#...#.#...#.....#",
        "#.#####.#.#######",
        "#.....#.#.......#",
        "#####.#.#######.#",
        "#.....#.....#...#",
        "#.###########.#.#",
        "#.............#G#",
        "#################",
    ],
]

# ---------------------------------------------------------------------------
# World 3 — Lost in the Dark.  The hard world: no friendly patterns left to
# count, just real labyrinths that grow level by level.  Every one of these is
# loop-free, so the left-hand rule from World 2 walks all of them — the work is
# writing it once, shortening it, and trusting it on a maze you can't eyeball:
#         while not at_goal():
#             turn_left()
#             while wall_ahead():
#                 turn_right()
#             move()
# ---------------------------------------------------------------------------
WORLD3_MAZES = [
    # 1 — the way in. Dead ends from the first step; nothing to count.
    [
        "#############",
        "#S..#...#...#",
        "###.#.#.#.#.#",
        "#...#.#...#.#",
        "#.###.#####.#",
        "#.#...#...#.#",
        "#.#.###.#.#.#",
        "#.#.#...#G#.#",
        "#.#.#.#####.#",
        "#...#.......#",
        "#############",
    ],
    # 2 — the goal is buried in the middle now, not out on an edge.
    [
        "###############",
        "#S#...#...#...#",
        "#.#.#.#.#.#.#.#",
        "#...#.#.#G#.#.#",
        "#####.#.###.#.#",
        "#.....#.#...#.#",
        "#.#####.#.###.#",
        "#.#...#.....#.#",
        "#.#.#.#######.#",
        "#...#.........#",
        "###############",
    ],
    # 3 — taller. Same few lines; try to shorten them instead of adding more.
    [
        "###############",
        "#S#.......#...#",
        "#.#.#####.#.#.#",
        "#...#.....#.#.#",
        "#####.#####.#.#",
        "#...#.#.....#.#",
        "#.#.#.#.#####.#",
        "#G#.#.#...#...#",
        "###.#.###.#.###",
        "#...#.....#...#",
        "#.###########.#",
        "#.............#",
        "###############",
    ],
    # 4 — wider, and the exit sits behind a long detour.
    [
        "#################",
        "#S#.....#.......#",
        "#.#.###.#.#####.#",
        "#.#.#G..#...#...#",
        "#.#.#######.#.#.#",
        "#.#.......#.#.#.#",
        "#.#######.#.#.#.#",
        "#...#...#...#.#.#",
        "###.#.#.#####.###",
        "#...#.#.#...#...#",
        "#.###.#.#.#.###.#",
        "#.....#...#.....#",
        "#################",
    ],
    # 5 — halfway. Roughly a hundred steps of maze between you and the flag.
    [
        "#################",
        "#S#...#.....#...#",
        "#.#.#.#.###.#.#.#",
        "#.#.#...#...#.#.#",
        "#.#.#####.###.#.#",
        "#.#.#.....#...#.#",
        "#.#.#.###.#.###.#",
        "#.#G#...#.#...#.#",
        "#.###.#.#####.#.#",
        "#...#.#.....#.#.#",
        "###.#####.###.#.#",
        "#...#...#.....#.#",
        "#.###.#.#######.#",
        "#.....#.........#",
        "#################",
    ],
    # 6 — the wide one. Twenty-one columns; you may have to scroll to see it.
    [
        "#####################",
        "#S#....G#...#.......#",
        "#.#.#####.#.#.#####.#",
        "#.#.#.....#.....#...#",
        "#.#.#.###########.###",
        "#.#.#...#.......#...#",
        "#.#.###.#.#####.###.#",
        "#.#.....#.#...#...#.#",
        "#.#.#####.#.#.###.#.#",
        "#.#.#...#.#.#.....#.#",
        "#.###.#.#.#.#######.#",
        "#.....#...#.........#",
        "#####################",
    ],
    # 7 — the exit is three cells from the start, and nowhere near it.
    [
        "###################",
        "#S#...#.....#.....#",
        "#.#.#.#.###.#.###.#",
        "#.#G#.#.#...#.#.#.#",
        "#.###.#.#.###.#.#.#",
        "#...#...#.......#.#",
        "###.#############.#",
        "#...#...........#.#",
        "#.###.#########.#.#",
        "#.....#...#.....#.#",
        "#######.#.#.#####.#",
        "#.#.....#...#...#.#",
        "#.#.#########.#.#.#",
        "#.............#...#",
        "###################",
    ],
    # 8 — a hundred and thirty steps. Watch your run: it's a long walk.
    [
        "###################",
        "#S....#.......#G..#",
        "#####.#.#####.###.#",
        "#...#...#...#.#...#",
        "#.#.#####.#.#.#.###",
        "#.#.......#.#.#...#",
        "#.#######.###.###.#",
        "#.#.#.....#...#...#",
        "#.#.#.#####.###.###",
        "#...#.....#...#...#",
        "###.#####.###.#.#.#",
        "#.#.#...#.#...#.#.#",
        "#.#.#.#.#.#.#####.#",
        "#...#.#.#...#...#.#",
        "#.###.#.#####.#.#.#",
        "#.....#.......#...#",
        "###################",
    ],
    # 9 — the long straight at the top is the only easy part.
    [
        "#####################",
        "#S..................#",
        "###################.#",
        "#.#.........#.......#",
        "#.#.#######.#.#######",
        "#...#.#...#.#.#.....#",
        "#.###.#.#.#.#.###.#.#",
        "#.....#.#...#...#.#G#",
        "#####.#.#######.#.###",
        "#.....#.#.......#...#",
        "#.#####.#.#########.#",
        "#.#...#...#...#...#.#",
        "#.#.#.#####.#.#.#.#.#",
        "#...#.......#...#...#",
        "#####################",
    ],
    # 10 — Lost in the Dark. The biggest labyrinth in the game, and the same
    #      four lines that beat level 1 walk every step of it.
    [
        "#####################",
        "#S..#.......#.......#",
        "###.#.#####.#.#####.#",
        "#...#.#...#...#.....#",
        "#.###.#.#.#####.#####",
        "#...#...#.....#...#.#",
        "###.#####.###.###.#.#",
        "#.#.#...#.#...#.....#",
        "#.#.#.#.###.#######.#",
        "#.#.#.#...#.......#.#",
        "#.#.#.###.#######.#.#",
        "#.#.#.#.........#.#G#",
        "#.#.#.#########.#.###",
        "#...#.......#...#...#",
        "#.#########.#.#####.#",
        "#...........#.......#",
        "#####################",
    ],
]

# World 4 breaks the one-size-fits-all solution. In every maze above, the exit
# touches a wall that connects — however indirectly — to the wall beside your
# start, which is exactly why the left-hand rule walks the whole thing. Here the
# exit is locked in a little wall box standing free in an open courtyard, with
# nothing joining it to the rest of the maze. A hand-on-the-wall bot can circle
# forever and never once touch that box. There is no shortcut left: read the
# map, work out the route to the doorway, and drive yourself there.
WORLD4_MAZES = [
    # 1 — the vault. Your old wall-following lines still run; watch them loop
    #     past the box without ever going in. Now steer there on purpose.
    [
        "#############",
        "#S#...#.....#",
        "#.#.#.#.###.#",
        "#...#.#.#...#",
        "#####.#.#.###",
        "#...#...#.#.#",
        "#.#.#####.#.#",
        "#.#.........#",
        "#.###..###..#",
        "#.#.....G#..#",
        "#.#.##.###.##",
        "#.#.........#",
        "#############",
    ],
    # 2 — find the doorway first, then plan backwards from it.
    [
        "###############",
        "#S....#.......#",
        "#####.#.#####.#",
        "#.#...#...#.#.#",
        "#.#.#####.#.#.#",
        "#.#.#...#...#.#",
        "#.#.#.#.#.....#",
        "#.#...#.#.###.#",
        "#.#####.#..G#.#",
        "#.#...#.#.###.#",
        "#.#.#.#.#.....#",
        "#...#.....#...#",
        "###############",
    ],
    # 3 — the box is tucked low. Count your way down before you count across.
    [
        "###############",
        "#S....#.#.....#",
        "#####.#.#.###.#",
        "#.....#...#...#",
        "#.#######.#.#.#",
        "#.#.....#.#.#.#",
        "#.###.#.#.#.#.#",
        "#.....#.#.#.#.#",
        "#######.#.#.#.#",
        "#...#.......#.#",
        "###.#.#.###.#.#",
        "#...#...#G#.#.#",
        "#.#####.#.#.#.#",
        "#.............#",
        "###############",
    ],
    # 4 — sixty-five steps of maze, and the doorway faces away from you.
    [
        "#################",
        "#S....#.#.....#.#",
        "#####.#.#.#.....#",
        "#.#...#...#.###.#",
        "#.#.###.###.#G..#",
        "#.#...#...#.###.#",
        "#.###.###.#.....#",
        "#...#.#...#.....#",
        "#.#.#.#.###.#####",
        "#.#...#.#.#.....#",
        "#.#####.#.#####.#",
        "#...#.....#...#.#",
        "###.#######.#.#.#",
        "#...........#...#",
        "#################",
    ],
    # 5 — a wide courtyard. Open floor is where wall-following gives up
    #     completely: with no wall to hold, it just spins on the spot.
    [
        "###################",
        "#S#.#...........#.#",
        "#.#.#.#.......#.#.#",
        "#.#.#.#.......#.#.#",
        "#.#.#.#..###..#.#.#",
        "#.#...#..#G.....#.#",
        "#.###.#..###..###.#",
        "#...#.#...........#",
        "###.#.#.......###.#",
        "#.#.#...#.......#.#",
        "#.#.#####.#####.#.#",
        "#.#.....#.....#.#.#",
        "#.#####.#######.#.#",
        "#...............#.#",
        "###################",
    ],
    # 6 — the courtyard is down in the corner this time.
    [
        "###################",
        "#S..#.....#.......#",
        "###.###.###.#####.#",
        "#.#...#.....#.....#",
        "#.###.#####.#.#####",
        "#...#.....#.#.....#",
        "#.#######.#####.#.#",
        "#.......#.....#.#.#",
        "#.......#####.#.#.#",
        "#...........#.#.#.#",
        "#..###..#####.#.#.#",
        "#..#G...#.....#.#.#",
        "#..###..#.#####.#.#",
        "#.......#.#.....#.#",
        "#.......#.#######.#",
        "#...#.............#",
        "###################",
    ],
    # 7 — twenty-one columns. The box is early, but the way in is not.
    [
        "#####################",
        "#S..#...............#",
        "###.#.###.......###.#",
        "#...#.#....###......#",
        "#.###.#.#..#G...###.#",
        "#.#.....#..###....#.#",
        "#.#######.......#.#.#",
        "#.....#...........#.#",
        "#####.#.###.#######.#",
        "#.....#.#...#.......#",
        "#.#####.#.#.#.#######",
        "#.#.....#.#.#.......#",
        "#.#.#####.#.#######.#",
        "#.#.#...#.#.#.......#",
        "#.#.#.#.#.#.#.#######",
        "#...#.#...#.........#",
        "#####################",
    ],
    # 8 — dead centre, and the only door is on the far side of the box.
    [
        "#####################",
        "#S....#.....#.......#",
        "#####.#.###.#.#####.#",
        "#.#...#...........#.#",
        "#.#.#####.......###.#",
        "#...#...#..###..#...#",
        "#.###.#.#..#G#..#.###",
        "#.#...#....#.#..#...#",
        "#.#.#####.......#.#.#",
        "#.#.#...........#.#.#",
        "#.#.###.#######.#.#.#",
        "#.#...#.........#.#.#",
        "#.###.#.###########.#",
        "#.#...#.....#.......#",
        "#.#.#######.#.#####.#",
        "#...#.........#.....#",
        "#####################",
    ],
    # 9 — sixty-one steps. Break it up: get to the courtyard, then to the door.
    [
        "#####################",
        "#S#...#.....#.......#",
        "#.#.#.#.#.#.#.###.###",
        "#...#.#.#.#.#...#...#",
        "#####.###.#.#######.#",
        "#...#.....#.........#",
        "#.#.###############.#",
        "#.#.....#.........#.#",
        "#.#######.###.###.#.#",
        "#.#...........#...#.#",
        "#.#.##.......##.###.#",
        "#...#...#.#...#.#.#.#",
        "#.###...#G#...#.#.#.#",
        "#.#.....###...#...#.#",
        "#.###.........#####.#",
        "#...................#",
        "#####################",
    ],
    # 10 — the Sealed Vault. Longest route in the game to a door two cells wide
    #      of nothing. Nobody pastes their way through this one.
    [
        "#####################",
        "#S#.........#...#...#",
        "#.###.#####.#.#.#.#.#",
        "#...#.....#...#...#.#",
        "###.###############.#",
        "#.#.............#...#",
        "#.#############.#.###",
        "#.............#.#...#",
        "#.#.......###.#.###.#",
        "#.#..#.#......#.#...#",
        "#.#..#G#..###.#.#.#.#",
        "#....###....#.#...#.#",
        "#.#.......#.#.#####.#",
        "#...........#.#...#.#",
        "#####.#.#######.#.#.#",
        "#.....#.........#...#",
        "#####################",
    ],
]

# World 5 turns the lights off. The map arrives blank: you only ever see the
# squares your character has actually stood next to, and what you uncover stays
# uncovered between runs. Nobody can hand this maze to someone else — or to a
# chatbot — because nobody can see it until they walk it. The loop the world
# teaches is EXPLORE, LOOK, then SOLVE: run something that gropes around in the
# dark, study the strip of map it lit up, and write the real route from that.
#
# The three stages of the world:
#   1-3  ordinary labyrinths. Your wall-following lines never needed eyes, so
#        they still walk these blind — a satisfying first win in the dark.
#   4-6  the corridors join back on themselves now. A hand on the wall goes
#        round and round forever, so it maps the maze but never finishes it.
#        Send it in to draw you a map, then drive the route yourself.
#   7-10 the vault returns, unlit. Wall-following can't reach it and you can't
#        see it — the only way through is to explore, read what you uncovered,
#        and plan the way in.
WORLD5_MAZES = [
    # 1 — first steps in the dark. A plain labyrinth: the wall-following lines
    #     from World 2 walk it without seeing a thing.
    [
        "#############",
        "#S#...#.....#",
        "#.#.#.#.#.###",
        "#.#G#...#...#",
        "#.#####.###.#",
        "#.....#...#.#",
        "#####.#####.#",
        "#...........#",
        "#############",
    ],
    # 2 — bigger, still fair. Notice how much of the map one run lights up.
    [
        "#############",
        "#S....#.....#",
        "#####.#####.#",
        "#...#.......#",
        "###.#######.#",
        "#.......#...#",
        "#.#####.#.###",
        "#.#...#G#...#",
        "#.#.#.#####.#",
        "#...#.......#",
        "#############",
    ],
    # 3 — sixty-two steps of pitch black. Last one your old lines beat on their
    #     own; from here they only draw the map.
    [
        "###############",
        "#S#...#...#G..#",
        "#.#.#.#.#.###.#",
        "#...#.#.#...#.#",
        "#####.#.###.#.#",
        "#.....#.#...#.#",
        "#.#####.#.###.#",
        "#...#...#.#...#",
        "###.#.###.#.#.#",
        "#.....#.....#.#",
        "###############",
    ],
    # 4 — the corridors loop. Run your wall-follower and watch it circle until
    #     it runs out of steps — but look what it uncovered on the way.
    [
        "###############",
        "#S..#.........#",
        "###.#.###.##..#",
        "#.#.#.#...#...#",
        "#.#.#.#.#.#.###",
        "#...#.#.#.....#",
        "#.###.#.#####.#",
        "#...#.#.#G..#.#",
        "###.#.#.#.#.#.#",
        "#...#.#.#.....#",
        "#.###.#.#.#####",
        "#.....#.......#",
        "###############",
    ],
    # 5 — more loops. Two runs light up most of it: one to explore, one to win.
    [
        "#################",
        "#S..#.....#.....#",
        "###.#.#.#.#.#...#",
        "#.#.#.#.#.#.#.#.#",
        "#.#.#.#.#.#.#.###",
        "#.#.#..G#...#...#",
        "#...#.###.###.#.#",
        "#.#.#.......#...#",
        "#.#.###.#####.#.#",
        "#.#...#.#...#.#.#",
        "#.##..###.#.#.#.#",
        "#.........#...#.#",
        "#################",
    ],
    # 6 — wide open in places, which is worse: a hand on the wall wanders the
    #     rooms and comes back where it started.
    [
        "#################",
        "#S....#.........#",
        "#####.###.#.#.#.#",
        "#.....#...#..G#.#",
        "#.#####.#.#####.#",
        "#.....#.#.......#",
        "#.#.#.#.#.#######",
        "#.....#.........#",
        "#.###########.#.#",
        "#...#...........#",
        "###.###.###.#.#.#",
        "#.#...#...#...#.#",
        "#.###.##..#####.#",
        "#.........#.....#",
        "#################",
    ],
    # 7 — the vault, unlit. It's boxed off in a courtyard you haven't found yet.
    #     Explore first; there is nothing to solve until you've seen it.
    [
        "###################",
        "#S......#.......#.#",
        "#######.###.###.#.#",
        "#.....#...#...#.#.#",
        "#.#.#####.#.#...#.#",
        "#.#.#.....#.#.#.#.#",
        "#.#...#######.#.#.#",
        "#.#...#...........#",
        "#.#####.###.......#",
        "#.#...#.#....###..#",
        "#.#.#.#.###..#G...#",
        "#...#.#.#....###..#",
        "#####.#.#.#.......#",
        "#.......#.........#",
        "###################",
    ],
    # 8 — find the courtyard, then find the one doorway in the box.
    [
        "###################",
        "#S....#...#.......#",
        "#####.###.#.#.###.#",
        "#.....#...#.#.#...#",
        "#.#.#.#.###...###.#",
        "#.#...#.....#...#.#",
        "#.###.#########.#.#",
        "#...#...#.......#.#",
        "#.#.###.#.#######.#",
        "#.#.#...#.#.......#",
        "#.###.###.#.......#",
        "#.#...#...#..###..#",
        "#....##.###..#G...#",
        "#.#...#.#.#..###..#",
        "#.###.#.#.#.......#",
        "#.......#.........#",
        "###################",
    ],
    # 9 — eighty-eight steps, none of them visible when you start.
    [
        "#####################",
        "#S#.......#.........#",
        "#.#.#####.#######.#.#",
        "#.#...#...#.....#.#.#",
        "#.###.#.###.###.#.#.#",
        "#.#...#.....#.#...#.#",
        "#.#.#########.###.#.#",
        "#.#.......#.....#...#",
        "#.###.#.#.#.#..##.#.#",
        "#...#...#.#.#.......#",
        "###.#####.#.#.......#",
        "#...#...#.#.#..###..#",
        "#.###.#.#.#.#...G#..#",
        "#.....#.#.#.#..###..#",
        "#####.#.#.#.#.......#",
        "#.........#.........#",
        "#####################",
    ],
    # 10 — the Black Vault. Ninety-six steps in the dark to a door you have to
    #      discover before you can aim at it. The last maze in the game.
    [
        "#####################",
        "#S#...#.........#...#",
        "#.#.#.###.#####.#.#.#",
        "#.#.#.....#...#.....#",
        "#.#.#######..######.#",
        "#...#.....#...#...#.#",
        "#####.#.#.#.#.#.#.#.#",
        "#...#.#.....#...#...#",
        "#.###.###############",
        "#.....#...#.........#",
        "#.#####.#.#.#.......#",
        "#.....#.#...#..#.#..#",
        "#####.###.#.#..#G#..#",
        "#...#...#......###..#",
        "#.###.#.####........#",
        "#...................#",
        "#####################",
    ],
]

# The worlds a student can play. Each is an independent ladder of levels with
# its own progress, unlocks and per-level leaderboards.
QUEST_LEVELS = [
    {
        "title": "Pattern Foundry",
        "chapter": "Mission 01",
        "brief": "The assembly line repeats one metal tooth three times. Teach the bot that shape once, then call it in a loop.",
        "objective": "Reach the uplink using a helper function and a for loop.",
        "concepts": ["def", "for", "decomposition"],
        "starter": "def tooth():\n    # Program one repeating section.\n    pass\n\nfor repeat in range(3):\n    tooth()",
    },
    {
        "title": "Search Protocol",
        "chapter": "Mission 02",
        "brief": "A long rescue grid has forks and dead ends. Move counts will not survive it; the bot needs a rule it can repeat at every junction.",
        "objective": "Write a sensor-driven algorithm that navigates the whole labyrinth.",
        "concepts": ["while", "if", "sensors"],
        "starter": "while not at_goal():\n    # Sense the walls, decide, then move.\n    pass",
    },
    {
        "title": "The Sealed Archive",
        "chapter": "Mission 03",
        "brief": "The uplink sits inside a freestanding vault. A simple wall follower circles forever, so split the job into phases and plan the doorway approach.",
        "objective": "Combine a reusable exploration function with a precise vault entry plan.",
        "concepts": ["functions", "state", "debugging"],
        "starter": "def reach_courtyard():\n    # Write a reusable exploration phase.\n    pass\n\ndef enter_vault():\n    # Add the precise final approach.\n    pass\n\nreach_courtyard()\nenter_vault()",
    },
    {
        "title": "Blackout Protocol",
        "chapter": "Mission 04",
        "brief": "No map. One lamp. The vault is somewhere in the dark, and every run keeps the squares you discover. Explore, inspect the evidence, then revise.",
        "objective": "Use code to explore an unknown system, then refine it into a complete solution.",
        "concepts": ["experimentation", "algorithms", "refinement"],
        "starter": "# Start with an exploration algorithm.\n# Use print() to leave yourself debugging notes.\nwhile not at_goal():\n    pass",
    },
]

QUEST_MAZES = [
    WORLD1_MAZES[9],   # a repeating battlement pattern
    WORLD2_MAZES[13],  # the deep labyrinth finale
    WORLD4_MAZES[0],   # a goal inside a freestanding vault
    WORLD5_MAZES[9],   # the same idea, large and dark
]

WORLDS = [
    {"name": "World 1 — Maze Basics",
     "blurb": "Loops, functions and your first sensors.",
     "mazes": WORLD1_MAZES},
    {"name": "World 2 — The Deep Labyrinth",
     "blurb": "Bigger mazes, real dead ends, wall-following.",
     "mazes": WORLD2_MAZES},
    {"name": "World 3 — Lost in the Dark",
     "blurb": "Hard: no patterns to count, only true labyrinths.",
     "mazes": WORLD3_MAZES},
    {"name": "World 4 — The Sealed Vault",
     "blurb": "Hardest: the exit is walled off. Wall-following never gets in.",
     "mazes": WORLD4_MAZES},
    {"name": "World 5 — Blackout",
     "blurb": "The map starts blank. Explore it with code before you can solve it.",
     "mazes": WORLD5_MAZES,
     "fog": True},
    {"name": "Python Quest — Mission Control",
     "blurb": "Four substantial missions: build, generalize, debug, and explore.",
     "mazes": QUEST_MAZES,
     "levels": QUEST_LEVELS,
     "fog_levels": {3}},
]

QUEST_WORLD = len(WORLDS) - 1

# ---------------------------------------------------------------------------
# Bot Rally — one program, five different tracks, three leagues.
#
# This is deliberately separate from the normal world ladder. A route made of
# hard-coded move counts may win one trial, but only a real navigation
# algorithm can clear a whole league. Each league is built to defeat the
# previous league's easy answer (checked by test_server.py):
#   Rookie  — any sensor loop clears it; the plain wall follower does.
#   Pro     — the plain wall follower still clears it but earns no par stars;
#             mirrored tracks punish always using the same hand.
#   Expert  — the goal sits inside a vault: every wall follower circles
#             forever, and simply walking toward the goal gets stuck.
# Clearing every track in a league (Gold) unlocks the next one.
# ---------------------------------------------------------------------------
def mirror(maze):
    return [row[::-1] for row in maze]


def rally_track(name, maze, mirrored=False):
    # A mirrored track also starts facing West, so it's an exact mirror image:
    # whatever the right hand does on the original, the left does here.
    return {"name": name, "maze": mirror(maze) if mirrored else maze,
            "dir": 3 if mirrored else 1}


RALLY_LEAGUES = [
    {"key": "rookie", "name": "Rookie League",
     "blurb": "Five short tracks. Any loop that uses sensors can clear them.",
     "tracks": [
         rally_track("Corner Dash", WORLD1_MAZES[1]),
         rally_track("Switchback", WORLD1_MAZES[2]),
         rally_track("Spiral Run", WORLD1_MAZES[6]),
         rally_track("Branch Lab", WORLD1_MAZES[7]),
         rally_track("Final Circuit", WORLD1_MAZES[11]),
     ],
     "hints": [
         "Numbers only work on one route you already know. Sensors let your "
         "bot decide for itself. Try an if with wall_ahead().",
         "Your bot should repeat its decision until it arrives. A useful "
         "outer shape is:  while not at_goal():",
         "Pretend the bot keeps its right hand on the wall: check right first, "
         "turn away from walls, then move.\n\nwhile not at_goal():\n"
         "    if not wall_right():\n        turn_right()\n    ...",
     ]},
    {"key": "pro", "name": "Pro League",
     "blurb": "Bigger labyrinths, two of them mirrored. Clearing them is "
              "the easy part — beat par for the stars.",
     "tracks": [
         rally_track("Twin Forks", WORLD2_MAZES[9]),
         rally_track("Looking Glass", WORLD2_MAZES[11], mirrored=True),
         rally_track("Long Hall", WORLD2_MAZES[13]),
         rally_track("Long Hall, Mirrored", WORLD2_MAZES[13], mirrored=True),
         rally_track("Back Alley", WORLD3_MAZES[1], mirrored=True),
     ],
     "hints": [
         "Turning just to look at a wall costs an action. wall_right() and "
         "wall_left() check without turning.",
         "The right hand is perfect on some tracks and terrible on their "
         "mirror image. Could the bot choose which hand to use before it "
         "starts, using a goal sensor?",
         "Decide once, then follow that hand:\n\nuse_right = goal_right()\n"
         "while not at_goal():\n    if use_right:\n        ...\n    else:\n"
         "        ...",
     ]},
    {"key": "expert", "name": "Expert League",
     "blurb": "Each goal is locked in a vault in the middle. Wall followers "
              "circle it forever. You'll need a new idea.",
     "tracks": [
         rally_track("Vault Door", WORLD4_MAZES[5]),
         rally_track("Mirror Vault", WORLD4_MAZES[6], mirrored=True),
         rally_track("Courtyard", WORLD4_MAZES[8]),
         rally_track("Night Garden", WORLD5_MAZES[6]),
         rally_track("Deep Mirror", WORLD5_MAZES[7], mirrored=True),
     ],
     "hints": [
         "A wall follower never leaves the outer wall, so it never reaches a "
         "vault in the middle. What else could the bot pay attention to?",
         "Robots use the Bug algorithm: head toward the goal "
         "(goal_ahead/left/right). When blocked, follow the wall until "
         "distance_to_goal() is smaller than when you got stuck, then head "
         "for the goal again.",
         "while not at_goal():\n    if goal_ahead() and not wall_ahead():\n"
         "        move()\n    # ...turn toward the goal if you can...\n"
         "    else:\n        stuck_at = distance_to_goal()\n"
         "        # follow the wall while distance_to_goal() >= stuck_at",
     ]},
]
# Par is the fewest moves + turns that reach the goal, plus this much slack.
PAR_SLACK = 1.25

# Everyone joining today starts here (0 = World 1, 1 = World 2, …).
DEFAULT_WORLD = QUEST_WORLD


def mazes_of(p):
    """The maze list of the world this player is currently in."""
    # Rally runners use a tiny throw-away player with one injected maze. That
    # lets the battle-tested safe interpreter run tournament code without
    # changing the student's campaign position or scores.
    if "_arena_maze" in p:
        return [p["_arena_maze"]]
    return WORLDS[p["world"]]["mazes"]


def bkey(wi, mi):
    """Key used in a player's `best` dict — progress is tracked per world."""
    return f"{wi}:{mi}"


# Direction vectors, indexed 0=North,1=East,2=South,3=West.
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]
DIR_ARROWS = ["▲", "▶", "▼", "◀"]

COLORS = [
    "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
    "#42d4f4", "#f032e6", "#bfef45", "#fabed4", "#469990",
    "#9a6324", "#800000", "#808000", "#000075", "#e6beff",
]

# Cap per Run so a runaway loop can't freeze the game. Every move AND every
# loop iteration counts, so wall-following the biggest World 2 labyrinth burns
# roughly 700 — keep plenty of headroom above that.
MAX_STEPS = 2000
MAX_INT = 10 ** 9      # biggest number math may produce

# Fog of war (World 5). The character carries a lamp: standing anywhere lights
# the eight squares touching it, and shines down the corridor it faces until
# something blocks the beam. What's been lit stays lit — a run that crashes into
# a wall or spins until the step limit still leaves its map behind, so groping
# around in the dark is never wasted.
FOG_BEAM = 6           # how far the lamp reaches along the way you're facing
FOG_HIDDEN = "?"       # what an unlit square looks like to the browser

ADMIN_KEY = "0106"     # always the same, so ej never has to look it up
LOCKED_NAMES = {"ej"}  # /join refuses these names from any computer but the server's own
LOCAL_ADDRESSES = ("127.0.0.1", "::1", "::ffff:127.0.0.1")


def is_ej(p):
    """👑 ej's own test account: every level of every game is open, nothing to finish first."""
    return bool(p) and p["name"].lower() in LOCKED_NAMES


class MazeError(Exception):
    """A friendly, student-facing problem with their code."""


class Scope:
    """A set of variables. Function bodies get their own child scope so their
    variables don't leak out; name lookups fall back to the parent (globals)."""

    def __init__(self, parent=None, hint="steps = 3"):
        self.vars = {}
        self.parent = parent
        self.hint = parent.hint if parent is not None else hint

    def get(self, name):
        s = self
        while s is not None:
            if name in s.vars:
                return s.vars[name]
            s = s.parent
        raise MazeError(f"I don't know the variable '{name}'. "
                        f"Did you set it first, like:  {self.hint}")

    def set(self, name, value):
        self.vars[name] = value


def find_start(maze):
    for r, row in enumerate(maze):
        for c, ch in enumerate(row):
            if ch == "S":
                return r, c
    return 1, 1


def min_actions(maze, start_dir):
    """Fewest moves + turns from the start to the goal (a turn_around() is one
    action, like in the replay)."""
    start = (find_start(maze), start_dir)
    dist = {start: 0}
    queue = [start]
    for (r, c), d in queue:
        if maze[r][c] == "G":
            return dist[((r, c), d)]
        dr, dc = DIRS[d]
        steps = [((r, c), (d + t) % 4) for t in (1, 2, 3)]
        if maze[r + dr][c + dc] != "#":
            steps.append(((r + dr, c + dc), d))
        for nxt in steps:
            if nxt not in dist:
                dist[nxt] = dist[((r, c), d)] + 1
                queue.append(nxt)
    return None


for _league in RALLY_LEAGUES:
    for _track in _league["tracks"]:
        _track["par"] = math.ceil(min_actions(_track["maze"], _track["dir"])
                                  * PAR_SLACK)


def is_fogged(wi, mi=None):
    world = WORLDS[wi]
    return bool(world.get("fog") or
                (mi is not None and mi in world.get("fog_levels", set())))


def seen_set(p, wi, mi):
    """The squares this player has lit in one maze, as {(row, col)}. On disk
    they're "r,c" strings, because the player dict is saved to scores.json."""
    cells = p.setdefault("seen", {}).get(bkey(wi, mi), [])
    out = set()
    for cell in cells:
        r, _, c = str(cell).partition(",")
        if r.isdigit() and c.isdigit():
            out.add((int(r), int(c)))
    return out


def light_up(p, maze, seen):
    """Shine the lamp from where p is standing. Adds to `seen` and returns the
    squares newly lit, as (row, col, character) for the browser to paint in."""
    fresh = []

    def light(r, c):
        if 0 <= r < len(maze) and 0 <= c < len(maze[0]) and (r, c) not in seen:
            seen.add((r, c))
            fresh.append([r, c, maze[r][c]])

    for dr in (-1, 0, 1):           # everything you can touch
        for dc in (-1, 0, 1):
            light(p["row"] + dr, p["col"] + dc)
    dr, dc = DIRS[p["dir"]]         # plus the beam, until a wall stops it
    r, c = p["row"], p["col"]
    for _ in range(FOG_BEAM):
        r, c = r + dr, c + dc
        if not (0 <= r < len(maze) and 0 <= c < len(maze[0])):
            break
        light(r, c)
        if maze[r][c] == "#":
            break
    return fresh


def save_seen(p, wi, mi, seen):
    p.setdefault("seen", {})[bkey(wi, mi)] = [f"{r},{c}" for r, c in seen]


def fog_maze(maze, seen):
    """The maze as this player has actually seen it — everything else blank.
    The goal always shows through the dark, so groping around has a direction
    to grope in; only the way there is hidden."""
    return ["".join(ch if ch == "G" or (r, c) in seen else FOG_HIDDEN
                    for c, ch in enumerate(row))
            for r, row in enumerate(maze)]


# ---------------------------------------------------------------------------
# Shared game state (guarded by a lock because requests run on threads).
# ---------------------------------------------------------------------------
lock = threading.Lock()
players = {}          # player_id -> dict
next_player_num = [0]


def save_state():
    """Write everyone's progress to disk. Called while holding `lock`."""
    try:
        tmp = STATE_FILE + ".tmp"
        # dumps, not dump: dump writes piece by piece in slow Python, and every request waits on the lock meanwhile
        text = json.dumps({"players": players, "next": next_player_num[0],
                           "admin_key": ADMIN_KEY, "cycles_round": cycles_round,
                           "cake_class": cake_class,
                           "pixel_class": pixel_class,
                           "planet_class": planet_class_settings, "planet_levels": planet_levels})
        with open(tmp, "w") as f:
            f.write(text)
        os.replace(tmp, STATE_FILE)  # atomic: never leaves a half-written file
    except Exception:
        pass


BACKUPS_KEPT = 5


def back_up_state():
    """Copy the save file aside each time the server starts, keeping the
    last few and the biggest, so a bad day can be undone. Hand-made backups are left alone."""
    if not os.path.exists(STATE_FILE):
        return
    try:
        shutil.copy2(STATE_FILE, STATE_FILE + ".start-" + time.strftime("%Y%m%d-%H%M%S"))
        old = state_backups()
        biggest = biggest_backup(old)
        for path in old[:-BACKUPS_KEPT]:
            if path != biggest:
                os.remove(path)
    except OSError:
        pass


def state_backups():
    folder, name = os.path.split(STATE_FILE + ".start-")
    return sorted(os.path.join(folder, f) for f in os.listdir(folder or ".") if f.startswith(name))


def biggest_backup(paths):
    return max(paths, key=lambda path: (os.path.getsize(path), path))


def save_warning():
    """What to say when the server starts on a save that can't be read, or that has lost most of
    its students since a backup. Starting anyway would save over it."""
    def students(path):
        try:
            with open(path) as f:
                return len(json.load(f)["players"])
        except (OSError, ValueError, KeyError, TypeError):
            return None
    if not os.path.exists(STATE_FILE) or not state_backups():
        return ""
    best = biggest_backup(state_backups())
    now, then = students(STATE_FILE), students(best)
    if not then or (now is not None and now * 2 >= then):
        return ""
    what = "can't be read" if now is None else f"has only {now} student{'' if now == 1 else 's'}"
    return (f"  !! {os.path.basename(STATE_FILE)} {what}. A backup has {then}.\n"
            f"  !! To get them back: stop the server (Ctrl+C), then run\n"
            f"  !!   cp '{best}' '{STATE_FILE}'")


def load_state():
    """Restore progress saved by a previous run, if any."""
    if not os.path.exists(STATE_FILE):
        return
    try:
        with open(STATE_FILE) as f:
            data = json.load(f)
    except Exception:
        return
    for pid, p in data.get("players", {}).items():
        # Saves from before worlds existed keyed `best` by maze number alone
        # and had a single `unlocked` number; fold those into World 1.
        best = p.get("best", {})
        p["best"] = {(k if ":" in str(k) else bkey(0, int(k))): v
                     for k, v in best.items()}
        p.setdefault("world", 0)
        unlocked = p.get("unlocked", 0)
        p["unlocked"] = unlocked if isinstance(unlocked, dict) else {"0": unlocked}
        p.setdefault("seen", {})   # fogged worlds arrived after some saves did
        # Bot Rally had a single track set before leagues; that set is now the
        # Rookie League, so carry its best run and code over.
        if "arena_best" in p or "arena_code" in p:
            p.setdefault("rally", {}).setdefault("rookie", {
                "best": p.pop("arena_best", None),
                "code": p.pop("arena_code", ""), "hints": 0})
        # Character scores arrived after some saves did. Levels solved before
        # then get a flat placeholder bigger than any real solution, so those
        # solves still count — and the first re-run of the level always
        # replaces it with the student's real character count.
        chars = p.get("chars", {})
        p["chars"] = {k: chars.get(k, LEGACY_CHARS) for k in p["best"]}
        # Old saves can hold a name that was only zero-width marks: it showed
        # blank on the projector and the teacher's cards.
        p["name"] = clean_player_name(p.get("name", ""))[:20] or f"Player {pid[1:]}"
        players[pid] = p
    next_player_num[0] = data.get("next", len(players))
    # The Light Cycles round number and last replay arrived after some saves.
    saved_round = data.get("cycles_round") or {}
    cycles_round["number"] = int(saved_round.get("number", 0) or 0)
    cycles_round["last"] = saved_round.get("last") or None
    cake_class.update(data.get("cake_class") or {})
    pixel_class.update(data.get("pixel_class") or {})
    pixel_deeper_ground(data.get("pixel_class") or {})
    pixel_world_moved(data.get("pixel_class") or {})
    planet_class_settings.update(data.get("planet_class") or {})
    planet_levels.update(data.get("planet_levels") or {})
    # A level's author was saved when it was made: an old blank name is now a
    # Player name, so the level says the same name as the player's cards.
    for level in planet_levels.values():
        q = players.get(level.get("by"))
        if q:
            level["by_name"] = q["name"]
    for level in planet_levels.values():
        planet.add_class_level(level["key"], level["name"], level["by_name"], level["rows"])


def pixel_deeper_ground(saved):
    """The Hang out's ground got deeper (pixel.GROUND_DEEP went from 42 to 66), with the old
    strip of ground at its front. Drawings put out in the world and things in homes move
    once to the same spot on the screen as before."""
    if saved.get("deep66"):
        return
    move = lambda y: round((24 + 42 * y) / 66, 2) if isinstance(y, (int, float)) else y     # 128 + 42y on the screen before
    for row in pixel_class.get("placed", []):
        row["y"] = move(row.get("y"))
    for p in players.values():
        home = (p.get("pixel") or {}).get("home") or {}
        for room in [home] + list(home.get("rooms", [])) + ([home["top"]] if "top" in home else []):
            for item in room.get("items", []) + room.get("art", []):
                if "y" in item:
                    item["y"] = move(item["y"])
    pixel_class["deep66"] = True


def pixel_world_moved(saved):
    """Snowy hill, Candy land and Under the sea left the Hang out on Dec 10 and the play-pretend places
    went in before the Court room, so every place after the Night moved. Drawings put out in the world
    move once with their place. One that stood in a place that has gone moves to the Park."""
    if saved.get("world_dec10"):
        return
    level = (saved.get("hang") or {}).get("level", 0)
    old = (list(pixel.HANG_PLACES) + [name for at, name in ((1, "snowy"), (3, "candy"), (5, "space"), (7, "sea"), (8, "petpark")) if level >= at]
           + [pixel.MARKET, pixel.STREET, pixel.ART_PARK, pixel.COURT] + ([pixel.MUSEUM] if (saved.get("hang") or {}).get("museum") else []) + [pixel_magic.PARK, pixel.VILLAGE])
    new = hang_places()
    for row in pixel_class.get("placed", []):
        x = row.get("x")
        if not isinstance(x, (int, float)):
            continue
        at = int(x // pixel.PLACE_W)
        name = old[at] if 0 <= at < len(old) else None
        row["x"] = (new.index(name) * pixel.PLACE_W if name in new else 0) + x % pixel.PLACE_W
    pixel_class["world_dec10"] = True


def clean_player_name(name):
    """A name the class can actually see: zero-width and direction marks out,
    spaces tidied. An emoji name keeps its emoji (joiners included), and comes
    out unchanged."""
    invisible = dict.fromkeys(map(ord, "\u00ad\u180e\u200b\u2060\ufeff"
                                        "\u202a\u202b\u202c\u202d\u202e"
                                        "\u2061\u2062\u2063\u2064"))
    text = " ".join(str(name).translate(invisible).split())
    # Only joiners or combining marks left: that still looks blank on a card.
    if not any(unicodedata.category(ch) not in ("Cc", "Cf", "Mn", "Me", "Zs", "Zl", "Zp")
               for ch in text):
        return ""
    return text


def new_player(name):
    pid = f"p{next_player_num[0]}"
    next_player_num[0] += 1
    color = COLORS[len(players) % len(COLORS)]
    sr, sc = find_start(WORLDS[DEFAULT_WORLD]["mazes"][0])
    players[pid] = {
        "id": pid,
        "name": name[:20] or f"Player {pid[1:]}",
        "color": color,
        "world": DEFAULT_WORLD,
        "maze": 0,
        "row": sr,
        "col": sc,
        "dir": 1,          # facing East
        "best": {},        # "world:maze" -> lines of their shortest solution
        "chars": {},       # "world:maze" -> fewest characters that solved it
        "unlocked": {},    # "world" -> highest maze the teacher unlocked by hand
        "seen": {},        # "world:maze" -> squares lit so far in a fogged maze
        "code": "",        # what they're currently typing (for the big screen)
    }
    return players[pid]


def find_player_by_name(name):
    """A returning student who joins with the same name reattaches to their
    existing player instead of spawning a duplicate at maze 1."""
    key = name.strip().lower()
    if not key:
        return None
    for q in players.values():
        if q["name"].lower() == key:
            return q
    return None


def solved_count(p):
    return len(p["best"])


def total_lines(p):
    return sum(p["best"].values())


def total_chars(p):
    return sum(p["chars"].values())


def cleared(p):
    return bkey(p["world"], p["maze"]) in p["best"]


def solved_in_world(p, wi):
    prefix = f"{wi}:"
    return sum(1 for k in p["best"] if str(k).startswith(prefix))


def reset_to_start(p):
    sr, sc = find_start(mazes_of(p)[p["maze"]])
    # Mirrored rally tracks start facing West so they're a true mirror image.
    p["row"], p["col"], p["dir"] = sr, sc, p.get("_arena_dir", 1)


# ---------------------------------------------------------------------------
# C++ mode.  We tokenize and parse a small C++ subset ourselves and build the
# same Python ast nodes the interpreter below already understands, so both
# languages run through the one safe interpreter.  A for(init; test; post)
# loop becomes its own CppFor node so `continue` still runs the post step
# (the i++) exactly like real C++.
# ---------------------------------------------------------------------------
class CppSyntax(Exception):
    def __init__(self, line, msg):
        super().__init__(msg)
        self.line = line
        self.msg = msg


class CppFor:
    def __init__(self, init, test, post, body):
        self.init, self.test, self.post, self.body = init, test, post, body


CPP_KEYWORDS = {"int", "bool", "void", "if", "else", "while", "for",
                "return", "break", "continue", "true", "false"}
CPP_TWO_CHAR = ("++", "--", "+=", "-=", "*=", "/=", "%=",
                "==", "!=", "<=", ">=", "&&", "||")
CPP_ONE_CHAR = "+-*/%<>=!(){};,"
CPP_CMP = {"==": ast.Eq, "!=": ast.NotEq, "<": ast.Lt,
           "<=": ast.LtE, ">": ast.Gt, ">=": ast.GtE}
CPP_MATH = {"+": ast.Add, "-": ast.Sub, "*": ast.Mult,
            "/": ast.FloorDiv, "%": ast.Mod}
CPP_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)


def count_lines(code, lang):
    """Score a program: non-blank, non-comment lines. In C++ mode, lines
    holding only braces/semicolons are free, so both languages golf fairly."""
    if lang == "cpp":
        code = CPP_BLOCK_COMMENT.sub("", code)
        return len([l for l in code.splitlines()
                    if l.strip() and not l.strip().startswith("//")
                    and not set(l.strip()) <= set("{};")])
    return len([l for l in code.splitlines()
                if l.strip() and not l.strip().startswith("#")])


def count_chars(code, lang):
    """Score a program by size: non-whitespace characters, comments free.
    Lines mean little in C++ (a whole solution fits on one), so this is what
    the leaderboard actually ranks on. Whitespace is free in both languages so
    Python indentation and readable spacing never cost anything."""
    if lang == "cpp":
        code = CPP_BLOCK_COMMENT.sub("", code)
        code = "\n".join(l.split("//")[0] for l in code.splitlines())
    else:
        code = "\n".join(l for l in code.splitlines()
                         if not l.strip().startswith("#"))
    return len(re.sub(r"\s", "", code))


def cpp_tokenize(code):
    toks = []   # (kind, value, line) — kinds: num, name, kw, op
    i, line, n = 0, 1, len(code)
    while i < n:
        c = code[i]
        if c == "\n":
            line += 1
            i += 1
        elif c.isspace():
            i += 1
        elif code.startswith("//", i):
            j = code.find("\n", i)
            i = n if j < 0 else j
        elif code.startswith("/*", i):
            j = code.find("*/", i + 2)
            if j < 0:
                raise CppSyntax(line, "this /* comment never closes with */")
            line += code.count("\n", i, j)
            i = j + 2
        elif c.isdigit():
            j = i
            while j < n and code[j].isdigit():
                j += 1
            toks.append(("num", int(code[i:j]), line))
            i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < n and (code[j].isalnum() or code[j] == "_"):
                j += 1
            w = code[i:j]
            toks.append(("kw" if w in CPP_KEYWORDS else "name", w, line))
            i = j
        elif code[i:i + 2] in CPP_TWO_CHAR:
            toks.append(("op", code[i:i + 2], line))
            i += 2
        elif c in CPP_ONE_CHAR:
            toks.append(("op", c, line))
            i += 1
        else:
            raise CppSyntax(line, f"I don't understand the character '{c}'")
    toks.append(("eof", "", line))
    return toks


def cpp_arguments(params):
    return ast.arguments(posonlyargs=[], args=[ast.arg(arg=p) for p in params],
                         vararg=None, kwonlyargs=[], kw_defaults=[],
                         kwarg=None, defaults=[])


class CppParser:
    def __init__(self, code):
        self.toks = cpp_tokenize(code)
        self.i = 0

    def peek(self, ahead=0):
        return self.toks[min(self.i + ahead, len(self.toks) - 1)]

    def line(self):
        return self.peek()[2]

    def next(self):
        t = self.toks[self.i]
        if t[0] != "eof":
            self.i += 1
        return t

    def check(self, val, ahead=0):
        k, v, _ = self.peek(ahead)
        return v == val and k in ("op", "kw")

    def eat(self, val):
        if self.check(val):
            self.next()
            return True
        return False

    def expect(self, val, msg=None):
        if not self.eat(val):
            k, v, line = self.peek()
            raise CppSyntax(line, msg or (f"I expected '{val}' here" +
                            (f", not '{v}'" if v else "")))

    def parse_program(self):
        out = []
        while self.peek()[0] != "eof":
            out.extend(self.parse_stmt())
        return out

    # ---- statements (each returns a LIST of nodes) ----
    def parse_stmt(self):
        k, v, line = self.peek()
        if self.eat(";"):
            return []
        if k == "kw" and v in ("int", "bool", "void"):
            if self.peek(1)[0] == "name" and self.check("(", 2):
                return [self.parse_funcdef()]
            if v == "void":
                raise CppSyntax(line, "void is only for making functions, "
                                "like:  void zigzag() { ... }")
            return [self.parse_decl()]
        if self.check("if"):
            return [self.parse_if()]
        if self.check("while"):
            self.next()
            self.expect("(", "while needs parentheses:  while (condition) { ... }")
            test = self.parse_expr()
            self.expect(")")
            return [ast.While(test=test, body=self.parse_block(), orelse=[])]
        if self.check("for"):
            return [self.parse_for()]
        if self.check("return"):
            self.next()
            value = None if self.check(";") else self.parse_expr()
            self.expect(";", f"missing ';' after return on line {line}")
            return [ast.Return(value=value)]
        if self.check("break"):
            self.next()
            self.expect(";", f"missing ';' after break on line {line}")
            return [ast.Break()]
        if self.check("continue"):
            self.next()
            self.expect(";", f"missing ';' after continue on line {line}")
            return [ast.Continue()]
        if self.check("{"):
            return self.parse_block()
        if self.check("else"):
            raise CppSyntax(line, "this 'else' has no 'if' in front of it")
        node = self.parse_simple()
        self.expect(";", f"missing ';' at the end of line {line}")
        return [node]

    def parse_simple(self):
        """One command / assignment / i++ — WITHOUT the trailing ';'."""
        k, v, line = self.peek()
        if k == "op" and v in ("++", "--"):
            self.next()
            nk, name, _ = self.next()
            if nk != "name":
                raise CppSyntax(line, f"'{v}' needs a variable, like:  i{v}")
            return ast.AugAssign(target=ast.Name(id=name),
                                 op=ast.Add() if v == "++" else ast.Sub(),
                                 value=ast.Constant(value=1))
        if k == "name":
            nxt = self.peek(1)[1]
            if nxt in ("++", "--"):
                self.next(); self.next()
                return ast.AugAssign(target=ast.Name(id=v),
                                     op=ast.Add() if nxt == "++" else ast.Sub(),
                                     value=ast.Constant(value=1))
            if nxt == "=":
                self.next(); self.next()
                return ast.Assign(targets=[ast.Name(id=v)], value=self.parse_expr())
            if nxt in ("+=", "-=", "*=", "/=", "%="):
                self.next(); self.next()
                return ast.AugAssign(target=ast.Name(id=v), op=CPP_MATH[nxt[0]](),
                                     value=self.parse_expr())
        expr = self.parse_expr()
        if not isinstance(expr, ast.Call):
            raise CppSyntax(line, "this doesn't do anything on its own — "
                            "call a command like  move();  or assign:  x = 3;")
        return ast.Expr(value=expr)

    def parse_decl(self):
        _, typ, line = self.next()
        k, name, _ = self.next()
        if k != "name":
            raise CppSyntax(line, f"{typ} needs a variable name, like:  {typ} x = "
                            + ("3;" if typ == "int" else "true;"))
        if self.eat("="):
            value = self.parse_expr()
        else:
            value = ast.Constant(value=0 if typ == "int" else False)
        if self.check(","):
            raise CppSyntax(line, "declare one variable per line, please")
        self.expect(";", f"missing ';' at the end of line {line}")
        return ast.Assign(targets=[ast.Name(id=name)], value=value)

    def parse_funcdef(self):
        self.next()  # the return type
        _, name, _ = self.next()
        self.expect("(")
        params = []
        if not self.check(")"):
            while True:
                tk, tv, tl = self.next()
                if not (tk == "kw" and tv in ("int", "bool")):
                    raise CppSyntax(tl, "each parameter needs a type, "
                                    "like:  void go(int steps)")
                pk, pname, _ = self.next()
                if pk != "name":
                    raise CppSyntax(tl, "each parameter needs a name, "
                                    "like:  void go(int steps)")
                params.append(pname)
                if not self.eat(","):
                    break
        self.expect(")")
        if not self.check("{"):
            raise CppSyntax(self.line(), "a function body needs { } braces")
        return ast.FunctionDef(name=name, args=cpp_arguments(params),
                               body=self.parse_block(), decorator_list=[])

    def parse_if(self):
        self.next()
        self.expect("(", "if needs parentheses:  if (condition) { ... }")
        test = self.parse_expr()
        self.expect(")")
        body = self.parse_block()
        orelse = []
        if self.eat("else"):
            orelse = [self.parse_if()] if self.check("if") else self.parse_block()
        return ast.If(test=test, body=body, orelse=orelse)

    def parse_for(self):
        self.next()
        self.expect("(", "for loops look like:  for (int i = 0; i < 4; i++) { ... }")
        if self.eat(";"):
            init = []
        elif self.peek()[0] == "kw" and self.peek()[1] in ("int", "bool"):
            init = [self.parse_decl()]        # parse_decl eats its own ';'
        else:
            init = [self.parse_simple()]
            self.expect(";", "for needs two ';' inside the ( ):  "
                        "for (int i = 0; i < 4; i++)")
        test = ast.Constant(value=True) if self.check(";") else self.parse_expr()
        self.expect(";", "for needs two ';' inside the ( ):  "
                    "for (int i = 0; i < 4; i++)")
        post = [] if self.check(")") else [self.parse_simple()]
        self.expect(")")
        return CppFor(init, test, post, self.parse_block())

    def parse_block(self):
        if self.eat("{"):
            out = []
            while not self.check("}"):
                if self.peek()[0] == "eof":
                    raise CppSyntax(self.line(), "a '{' was never closed with '}'")
                out.extend(self.parse_stmt())
            self.next()
            return out
        return self.parse_stmt()      # C++ allows a braceless single statement

    # ---- expressions (precedence: || then && then compare, + -, * / %, !) ----
    def parse_expr(self):
        node = self.parse_and()
        if self.check("||"):
            values = [node]
            while self.eat("||"):
                values.append(self.parse_and())
            return ast.BoolOp(op=ast.Or(), values=values)
        return node

    def parse_and(self):
        node = self.parse_cmp()
        if self.check("&&"):
            values = [node]
            while self.eat("&&"):
                values.append(self.parse_cmp())
            return ast.BoolOp(op=ast.And(), values=values)
        return node

    def parse_cmp(self):
        left = self.parse_add()
        k, v, line = self.peek()
        if k == "op" and v in CPP_CMP:
            self.next()
            right = self.parse_add()
            nk, nv, nline = self.peek()
            if nk == "op" and nv in CPP_CMP:
                raise CppSyntax(nline, "compare two things at a time, "
                                "like:  a < b && b < c")
            return ast.Compare(left=left, ops=[CPP_CMP[v]()], comparators=[right])
        if k == "op" and v == "=":
            raise CppSyntax(line, "use == to compare (a single = assigns)")
        return left

    def parse_add(self):
        node = self.parse_mul()
        while self.peek()[0] == "op" and self.peek()[1] in ("+", "-"):
            _, v, _ = self.next()
            node = ast.BinOp(left=node, op=CPP_MATH[v](), right=self.parse_mul())
        return node

    def parse_mul(self):
        node = self.parse_unary()
        while self.peek()[0] == "op" and self.peek()[1] in ("*", "/", "%"):
            _, v, _ = self.next()
            node = ast.BinOp(left=node, op=CPP_MATH[v](), right=self.parse_unary())
        return node

    def parse_unary(self):
        k, v, line = self.peek()
        if k == "op" and v in ("!", "-", "+"):
            self.next()
            ops = {"!": ast.Not, "-": ast.USub, "+": ast.UAdd}
            return ast.UnaryOp(op=ops[v](), operand=self.parse_unary())
        if k == "op" and v in ("++", "--"):
            raise CppSyntax(line, f"put {v} on its own line, like:  i{v};")
        return self.parse_primary()

    def parse_primary(self):
        k, v, line = self.next()
        if k == "num":
            return ast.Constant(value=v)
        if k == "kw" and v in ("true", "false"):
            return ast.Constant(value=(v == "true"))
        if k == "op" and v == "(":
            node = self.parse_expr()
            self.expect(")")
            return node
        if k == "name":
            if self.eat("("):
                args = []
                if not self.check(")"):
                    args.append(self.parse_expr())
                    while self.eat(","):
                        args.append(self.parse_expr())
                self.expect(")", f"missing ')' for {v}( on line {line}")
                return ast.Call(func=ast.Name(id=v), args=args, keywords=[])
            return ast.Name(id=v)
        raise CppSyntax(line, f"I wasn't expecting '{v}' here" if v
                        else "your code ends in the middle of something")


# ---------------------------------------------------------------------------
# Running a student's code.  We parse it with Python's own parser (or the C++
# parser above) but only allow move/turn commands and simple control flow —
# so it's safe to run on your laptop (no imports, no file access, no
# arbitrary code).
# ---------------------------------------------------------------------------
def run_code(p, code, lang="python"):
    log = []
    n_lines = count_lines(code, lang)
    n_chars = count_chars(code, lang)

    if lang == "cpp":
        try:
            body = CppParser(code).parse_program()
        except CppSyntax as e:
            return {"log": [f"❌ Syntax error on line {e.line}: {e.msg}.",
                             "   Check your ; { } ( ) — every command ends with ';'"],
                    "trace": []}
    else:
        try:
            body = ast.parse(code).body
        except SyntaxError as e:
            return {"log": [f"❌ Syntax error on line {e.lineno or '?'}: {e.msg}",
                             "   Check your ( ) and add ':' after  for i in range(n)"],
                    "trace": []}

    # Every Run starts the character over at the maze's start, so students
    # must write a full solution instead of nudging forward one move at a time.
    reset_to_start(p)
    if n_lines:
        log.append("🔄 Back to the start — running your whole program…")
    maze = mazes_of(p)[p["maze"]]
    steps = [0]

    # In a fogged world the lamp lights squares as the character walks, and each
    # frame carries the ones it just lit so the browser can uncover them live.
    fog = is_fogged(p["world"], p["maze"])
    seen = seen_set(p, p["world"], p["maze"]) if fog else set()
    lit_before = len(seen)

    def lamp():
        return light_up(p, maze, seen) if fog else []

    # Snapshot of position/facing after every move/turn, so the frontend can
    # animate the character walking the path instead of jumping to the end.
    trace = [{"row": p["row"], "col": p["col"], "dir": p["dir"], "lit": lamp()}]
    visited = {(p["row"], p["col"])}   # squares stood on this run

    def snapshot():
        trace.append({"row": p["row"], "col": p["col"], "dir": p["dir"],
                      "lit": lamp()})
        visited.add((p["row"], p["col"]))

    class Solved(Exception):
        pass

    class StepLimit(Exception):
        pass

    def tick():
        steps[0] += 1
        if steps[0] > MAX_STEPS:
            raise StepLimit()

    def solve():
        idx = bkey(p["world"], p["maze"])
        prev = p["chars"].get(idx)
        if prev is None or n_chars < prev:
            p["chars"][idx] = n_chars
            p["best"][idx] = n_lines   # the lines that came with the record run
        if "_arena_maze" in p:
            # The rally page shows actions and par itself.
            log.append("🎉 Reached the goal!")
            return
        quest = p["world"] == QUEST_WORLD
        if prev is None:
            log.append(f"🎉 {'Mission complete' if quest else 'You reached the exit'} "
                       f"in {n_chars} characters ({n_lines} line(s))!")
            log.append("   Review what worked, then open the next mission."
                       if quest else
                       "   Press ▶ Next Maze to move on — or shorten your "
                       "code first to climb the leaderboard.")
        elif n_chars < prev:
            log.append(f"✅ New best: {n_chars} characters (was {prev})! "
                       "Nice optimizing.")
            log.append("   Your mission is still complete; keep refining or move on."
                       if quest else
                       "   Press ▶ Next Maze when you're happy with it.")
        else:
            log.append(f"🎉 {'Mission complete' if quest else 'Reached the exit'} "
                       f"in {n_chars} characters. "
                       f"Your best here is {p['chars'][idx]}.")
            log.append("   Open the next mission, or keep experimenting here."
                       if quest else
                       "   Press ▶ Next Maze to continue, or keep shortening.")

    def do_move(n):
        for _ in range(n):
            tick()
            dr, dc = DIRS[p["dir"]]
            nr, nc = p["row"] + dr, p["col"] + dc
            if maze[nr][nc] == "#":
                log.append(f"🧱 Bumped into a wall at row {p['row']}, col {p['col']}.")
                return
            p["row"], p["col"] = nr, nc
            snapshot()
            if maze[nr][nc] == "G":
                solve()
                raise Solved()

    def do_turn(delta, word):
        p["dir"] = (p["dir"] + delta) % 4
        snapshot()
        # The missions and the rally replay every turn on the map, so only the
        # classic maze library spells them out in the log.
        if p["world"] != QUEST_WORLD and "_arena_maze" not in p:
            log.append(f"{word} Now facing {DIR_ARROWS[p['dir']]}.")

    # Sensors — yes/no questions students ask inside if / while conditions.
    def wall_ahead():
        dr, dc = DIRS[p["dir"]]
        return maze[p["row"] + dr][p["col"] + dc] == "#"

    SENSORS = {
        "wall_ahead": wall_ahead,
        "at_goal": lambda: maze[p["row"]][p["col"]] == "G",
        "can_move": lambda: not wall_ahead(),
    }

    if "_arena_maze" in p:
        # Bot Rally gets extra sensors so students can invent their own
        # algorithms. The missions keep the three above.
        goal = next((r, c) for r, row in enumerate(maze)
                    for c, ch in enumerate(row) if ch == "G")

        def wall_on(turn):
            dr, dc = DIRS[(p["dir"] + turn) % 4]
            return maze[p["row"] + dr][p["col"] + dc] == "#"

        def goal_side(turn):
            # Positive when the goal lies some distance that way (0 = ahead,
            # 1 = right, -1 = left) from where the bot stands and faces.
            dr, dc = DIRS[(p["dir"] + turn) % 4]
            return (goal[0] - p["row"]) * dr + (goal[1] - p["col"]) * dc > 0

        def visited_ahead():
            dr, dc = DIRS[p["dir"]]
            return (p["row"] + dr, p["col"] + dc) in visited

        SENSORS.update({
            "wall_left": lambda: wall_on(-1),
            "wall_right": lambda: wall_on(1),
            "goal_ahead": lambda: goal_side(0),
            "goal_left": lambda: goal_side(-1),
            "goal_right": lambda: goal_side(1),
            "distance_to_goal": lambda: (abs(goal[0] - p["row"])
                                         + abs(goal[1] - p["col"])),
            "visited_ahead": visited_ahead,
        })

    class ReturnValue(Exception):
        def __init__(self, value):
            self.value = value

    class BreakLoop(Exception):
        pass

    class ContinueLoop(Exception):
        pass

    global_scope = Scope(hint="int steps = 3;" if lang == "cpp" else "steps = 3")
    funcs = {}               # name -> ast.FunctionDef the student wrote
    depth = [0]              # how deep we are in nested function calls

    def truthy(v):
        return bool(v)

    def require_int(v, what):
        # bools are ints in Python, but for a maze we want real numbers.
        if isinstance(v, bool) or not isinstance(v, int):
            raise MazeError(f"{what} needs a whole number.")
        return v

    def int_binop(op, a, b, what):
        result = raw_binop(op, require_int(a, what), require_int(b, what))
        # Huge numbers get slow to multiply, and this runs while holding the
        # lock — so  x *= x  in a loop would freeze the whole class.
        if abs(result) > MAX_INT:
            raise MazeError("That number got too big. Keep math under a billion.")
        return result

    def raw_binop(op, a, b):
        if isinstance(op, ast.Add):
            return a + b
        if isinstance(op, ast.Sub):
            return a - b
        if isinstance(op, ast.Mult):
            return a * b
        if isinstance(op, ast.FloorDiv):
            if b == 0:
                raise MazeError("You can't divide by zero.")
            return a // b
        if isinstance(op, ast.Mod):
            if b == 0:
                raise MazeError("You can't divide by zero.")
            return a % b
        if isinstance(op, ast.Div):
            raise MazeError("Use // for whole-number division, like 10 // 2.")
        raise MazeError("That kind of math isn't allowed here.")

    def compare(op, a, b):
        try:
            if isinstance(op, ast.Eq):
                return a == b
            if isinstance(op, ast.NotEq):
                return a != b
            if isinstance(op, ast.Lt):
                return a < b
            if isinstance(op, ast.LtE):
                return a <= b
            if isinstance(op, ast.Gt):
                return a > b
            if isinstance(op, ast.GtE):
                return a >= b
        except TypeError:
            raise MazeError("Compare like with like: numbers with numbers or text with text.")
        raise MazeError("That comparison isn't allowed. Use  <  <=  >  >=  ==  !=")

    def eval_expr(node, scope):
        """Work out the value (a number or True/False) of an expression."""
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, bool)):
                return node.value
            if isinstance(node.value, str) and len(node.value) <= 200:
                return node.value
            raise MazeError("Use whole numbers, short text, or True/False here.")
        if isinstance(node, ast.Name):
            return scope.get(node.id)
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.Not):
                return not truthy(eval_expr(node.operand, scope))
            v = eval_expr(node.operand, scope)
            if isinstance(node.op, ast.USub):
                return -require_int(v, "a minus sign")
            if isinstance(node.op, ast.UAdd):
                return +require_int(v, "a plus sign")
            raise MazeError("That operator isn't allowed.")
        if isinstance(node, ast.BinOp):
            return int_binop(node.op, eval_expr(node.left, scope),
                             eval_expr(node.right, scope), "math")
        if isinstance(node, ast.BoolOp):
            wanted = isinstance(node.op, ast.Or)   # or wants the first truthy one
            result = eval_expr(node.values[0], scope)
            for v in node.values[1:]:
                if truthy(result) == wanted:
                    return result
                result = eval_expr(v, scope)
            return result
        if isinstance(node, ast.Compare):
            left = eval_expr(node.left, scope)
            for op, comp in zip(node.ops, node.comparators):
                right = eval_expr(comp, scope)
                if not compare(op, left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.Call):
            return call_fn(node, scope)
        raise MazeError("I can't understand that. Use numbers, variables, "
                        "commands, and + - * // % with < > == and / or / not.")

    def eval_range(call, scope):
        args = [require_int(eval_expr(a, scope), "range()") for a in call.args]
        if not 1 <= len(args) <= 3:
            raise MazeError("range() takes 1 to 3 numbers.")
        if len(args) == 3 and args[2] == 0:
            raise MazeError("range() step can't be 0.")
        return range(*args)

    def call_user(fn, args):
        tick()  # each call counts, so runaway recursion hits the step limit
        if len(args) != len(fn.args.args):
            raise MazeError(f"{fn.name}() expected {len(fn.args.args)} thing(s) "
                            f"but got {len(args)}.")
        depth[0] += 1
        if depth[0] > 100:
            depth[0] -= 1
            raise MazeError(f"{fn.name}() called itself too many times.")
        local = Scope(global_scope)
        for param, val in zip(fn.args.args, args):
            local.set(param.arg, val)
        try:
            exec_block(fn.body, local)
        except ReturnValue as r:
            return r.value
        except (BreakLoop, ContinueLoop):
            raise MazeError("break and continue only work inside a loop.")
        finally:
            depth[0] -= 1
        return None

    def call_fn(call, scope):
        if not isinstance(call.func, ast.Name):
            raise MazeError("I can only call plain commands, like  move()")
        if call.keywords:
            raise MazeError("Commands don't take name=value arguments here.")
        name = call.func.id
        args = [eval_expr(a, scope) for a in call.args]
        if name == "print":
            if len(args) > 4:
                raise MazeError("print() can show up to four things at once.")
            log.append("› " + " ".join(str(value) for value in args))
            return None
        if name == "move":
            do_move(require_int(args[0], "move()") if args else 1)
            return None
        if name == "turn_left":
            do_turn(-1, "↺ Turned left.")
            return None
        if name == "turn_right":
            do_turn(1, "↻ Turned right.")
            return None
        if name == "turn_around":
            do_turn(2, "↔ Turned around.")
            return None
        if name in SENSORS:
            if args:
                raise MazeError(f"{name}() doesn't take anything in the ( ).")
            return SENSORS[name]()
        if name == "range":
            if lang == "cpp":
                raise MazeError("there's no range() in C++ — count with a for "
                                "loop:  for (int i = 0; i < 4; i++)")
            raise MazeError("range() only goes inside a for loop, "
                            "like:  for i in range(4):")
        if name in funcs:
            return call_user(funcs[name], args)
        raise MazeError(f"I don't know the command '{name}'. Try move(), print(), "
                        "turn_left(), turn_right(), turn_around(), or a "
                        "function you made with "
                        + ("void." if lang == "cpp" else "def."))

    def exec_block(stmts, scope):
        for node in stmts:
            if isinstance(node, ast.For):
                if not (isinstance(node.iter, ast.Call)
                        and getattr(node.iter.func, "id", None) == "range"):
                    raise MazeError("A for loop must use range(), "
                                    "like:  for i in range(4):")
                if not isinstance(node.target, ast.Name):
                    raise MazeError("Use a simple loop variable, "
                                    "like:  for i in range(4):")
                for val in eval_range(node.iter, scope):
                    tick()
                    scope.set(node.target.id, val)
                    try:
                        exec_block(node.body, scope)
                    except BreakLoop:
                        break
                    except ContinueLoop:
                        continue
            elif isinstance(node, ast.While):
                while truthy(eval_expr(node.test, scope)):
                    tick()  # counts toward MAX_STEPS so a loop can't freeze us
                    try:
                        exec_block(node.body, scope)
                    except BreakLoop:
                        break
                    except ContinueLoop:
                        continue
            elif isinstance(node, CppFor):
                exec_block(node.init, scope)
                while truthy(eval_expr(node.test, scope)):
                    tick()
                    try:
                        exec_block(node.body, scope)
                    except BreakLoop:
                        break
                    except ContinueLoop:
                        pass  # continue still runs the i++ below, like real C++
                    exec_block(node.post, scope)
            elif isinstance(node, ast.If):
                branch = node.body if truthy(eval_expr(node.test, scope)) else node.orelse
                exec_block(branch, scope)
            elif isinstance(node, ast.FunctionDef):
                a = node.args
                if (a.vararg or a.kwarg or a.kwonlyargs or a.defaults
                        or getattr(a, "posonlyargs", None) or node.decorator_list):
                    raise MazeError("Keep functions simple:  def go(a, b):  "
                                    "with no defaults or * arguments.")
                funcs[node.name] = node
            elif isinstance(node, ast.Return):
                raise ReturnValue(eval_expr(node.value, scope)
                                  if node.value is not None else None)
            elif isinstance(node, ast.Assign):
                if not node.targets or any(not isinstance(t, ast.Name)
                                           for t in node.targets):
                    raise MazeError("Assign to a simple name, like:  steps = 3")
                val = eval_expr(node.value, scope)
                for t in node.targets:
                    scope.set(t.id, val)
            elif isinstance(node, ast.AugAssign):
                if not isinstance(node.target, ast.Name):
                    raise MazeError("Assign to a simple name, like:  steps += 1")
                cur = scope.get(node.target.id)
                val = eval_expr(node.value, scope)
                scope.set(node.target.id, int_binop(node.op, cur, val, node.target.id))
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                call_fn(node.value, scope)
            elif isinstance(node, ast.Pass):
                pass
            elif isinstance(node, ast.Break):
                raise BreakLoop()
            elif isinstance(node, ast.Continue):
                raise ContinueLoop()
            else:
                raise MazeError("That line isn't something I can run here.")

    def done(solved=False):
        """Hand back the run — and in a fogged world keep whatever the lamp lit,
        even if the program crashed or looped forever. Exploring always pays."""
        if fog:
            save_seen(p, p["world"], p["maze"], seen)
            fresh = len(seen) - lit_before
            if not solved:
                log.append(f"🔦 Lit {fresh} new square(s) — {len(seen)} of the "
                           f"map uncovered so far. What you found stays found."
                           if fresh else
                           "🔦 Nothing new in the dark that time — try steering "
                           "somewhere you haven't been.")
        return {"log": log, "trace": trace}

    try:
        exec_block(body, global_scope)
    except Solved:
        return done(solved=True)
    except StepLimit:
        log.append("⏹ That ran too long — did a loop repeat too many times?")
        return done()
    except (BreakLoop, ContinueLoop):
        log.append("⚠️ break and continue only work inside a loop.")
    except ReturnValue:
        log.append("⚠️ return only works inside a function you made with def.")
    except MazeError as e:
        log.append("⚠️ " + str(e))
    except RecursionError:
        log.append("⚠️ That line is too deeply nested for me to follow — "
                   "try splitting it up.")

    if not log:
        log.append("Type a command and press Run!")
    return done()


def scoreboard():
    # Shorter code is better, so we rank by mazes solved (desc) then total
    # characters (asc). Lines come along for display only — in C++ everything
    # fits on one line, so they can't decide anything.
    return sorted(
        ({"name": q["name"], "color": q["color"], "solved": solved_count(q),
          "chars": total_chars(q), "lines": total_lines(q), "maze": q["maze"] + 1,
          "world": q["world"] + 1} for q in players.values()),
        key=lambda x: (-x["solved"], x["chars"], x["name"].lower()),
    )


def _arena_rank(score):
    """Lower tuple wins: clear more tracks, then earn more par stars, then use
    fewer actions and chars."""
    return (-score["solved"], -score.get("stars", 0), score["actions"],
            score["chars"], score.get("lines", 0))


def rally_league(key):
    return next((lg for lg in RALLY_LEAGUES if lg["key"] == key), None)


def rally_entry(p, key):
    """This player's saved code, best run and opened hints for one league."""
    return p.setdefault("rally", {}).setdefault(
        key, {"best": None, "code": "", "hints": 0})


def rally_gold(p, key):
    best = rally_entry(p, key)["best"]
    return bool(best) and best["solved"] == len(rally_league(key)["tracks"])


def rally_unlocked(p, index):
    """Rookie is always open. Each later league opens with Gold in the one
    before it, or when the teacher unlocks it from the admin page."""
    return (index == 0 or is_ej(p) or index <= p.get("rally_unlocked", 0)
            or rally_gold(p, RALLY_LEAGUES[index - 1]["key"]))


def rally_hints_used(p):
    return sum(entry.get("hints", 0) for entry in p.get("rally", {}).values())


def arena_scoreboard(key="rookie", limit=12):
    total = len(rally_league(key)["tracks"])
    rows = []
    for p in players.values():
        best = p.get("rally", {}).get(key, {}).get("best")
        if best:
            rows.append({
                "name": p["name"], "color": p["color"],
                "solved": best["solved"], "total": total,
                "stars": best.get("stars", 0),
                "actions": best["actions"], "chars": best["chars"],
                "lines": best.get("lines", 0),
                # Gold reached without opening a single hint in this league.
                "no_hints": best["solved"] == total and best.get("hints", 0) == 0,
            })
    rows.sort(key=lambda x: (_arena_rank(x), x["name"].lower()))
    return rows[:limit]


def run_arena(p, code, key="rookie"):
    """Test one Python program on every track of a league without touching
    the campaign.

    A student's best result per league is persistent. Ranking is
    lexicographic: cleared tracks first, then par stars, then actions taken
    on the cleared tracks, then program size. That gives beginners credit for
    partial progress and gives experts a real efficiency contest at 5/5.
    """
    league = rally_league(key)
    code = str(code)[:4000]
    entry = rally_entry(p, key)
    results = []
    solved_actions = 0

    for track in league["tracks"]:
        maze = track["maze"]
        sr, sc = find_start(maze)
        runner = {
            "id": "arena", "name": p["name"], "color": p["color"],
            "world": 0, "maze": 0, "row": sr, "col": sc, "dir": track["dir"],
            "best": {}, "chars": {}, "unlocked": {}, "seen": {},
            "code": code, "_arena_maze": maze, "_arena_dir": track["dir"],
        }
        out = run_code(runner, code, "python")
        solved = bkey(0, 0) in runner["best"]
        actions = max(0, len(out["trace"]) - 1)
        # The rally UI replays every track. Send each frame as a bare
        # [row, col, dir] so a 2,000-step trace stays small on classroom Wi-Fi.
        trace = [[f["row"], f["col"], f["dir"]] for f in out["trace"]]
        last = (out["trace"][-1] if out["trace"] else
                {"row": runner["row"], "col": runner["col"]})
        if solved:
            solved_actions += actions
        results.append({
            "name": track["name"], "maze": maze, "solved": solved,
            "actions": actions, "par": track["par"],
            "star": solved and actions <= track["par"], "trace": trace,
            "final": {"row": last["row"], "col": last["col"]},
            # Keep the student's print() lines (up to 40) so debugging notes
            # aren't pushed out by moves, plus the last lines of the run.
            "log": ([line for line in out["log"][:-12] if line.startswith("› ")][-40:]
                    + out["log"][-12:]),
        })

    candidate = {
        "solved": sum(1 for r in results if r["solved"]),
        "stars": sum(1 for r in results if r["star"]),
        "actions": solved_actions,
        "chars": count_chars(code, "python"),
        "lines": count_lines(code, "python"),
        "hints": entry["hints"],
        "code": code,
    }
    previous = entry["best"]
    is_best = previous is None or _arena_rank(candidate) < _arena_rank(previous)
    if is_best:
        entry["best"] = candidate
    entry["code"] = code

    return {
        "results": results, "score": candidate,
        "best": entry["best"], "new_best": is_best,
        "leaderboard": arena_scoreboard(key),
        "leagues": rally_summary(p),
    }


def rally_summary(p):
    """Every league as this player sees it: open or locked, and their best."""
    return [{"key": lg["key"], "name": lg["name"], "blurb": lg["blurb"],
             "tracks": len(lg["tracks"]), "unlocked": rally_unlocked(p, i),
             "best": rally_entry(p, lg["key"])["best"]}
            for i, lg in enumerate(RALLY_LEAGUES)]


def rally_state(p, key):
    """What the rally page needs for one league. Track names stay sealed until
    the player's first run there; hints are only sent once opened."""
    league = rally_league(key)
    entry = rally_entry(p, key)
    return {
        "you": {"name": p["name"], "color": p["color"]},
        "league": key,
        "leagues": rally_summary(p),
        "code": entry["code"],
        "best": entry["best"],
        "hints": league["hints"][:entry["hints"]],
        "hint_count": len(league["hints"]),
        "leaderboard": arena_scoreboard(key),
        "trial_count": len(league["tracks"]),
    }


def open_rally_hint(p, key):
    league = rally_league(key)
    entry = rally_entry(p, key)
    entry["hints"] = min(len(league["hints"]), entry["hints"] + 1)
    return league["hints"][:entry["hints"]]


# ---------------------------------------------------------------------------
# Light Cycles (/cycles): every student's steer() in one Tron-style battle
# royale. The game itself lives in cycles.py; this is the classroom side —
# saved bots, practice heats against the house bots, and season points.
# ---------------------------------------------------------------------------
cycles_round = {"number": 0, "last": None}   # the last battle, for replays
cycles_battle_lock = threading.Lock()

# Light Cycles has its own colours: bright on the dark arena (#0b111e, every
# one at least 5:1 contrast) and as different from each other and from the
# house bots as 24 colours can be (closest pair ~14 CIEDE2000). The first
# ones differ most, so small classes get the clearest set.
CYCLE_COLORS = [
    "#34b26f", "#cb3dff", "#d46c11", "#2be1ee", "#f9b8f9", "#94ff1a",
    "#ffc2b2", "#c4eec4", "#99b234", "#3499b2", "#d369a9", "#9988dd",
    "#c4ccee", "#ff291a", "#b29034", "#1affa3", "#ffad66", "#f4e2be",
    "#b8e4f9", "#e5e600", "#34b2a9", "#eea0b5", "#1ac2ff", "#ff8566",
]


def cycles_entry(p):
    entry = p.setdefault("cycles", {"code": "", "best": None, "points": 0,
                                    "rounds": 0, "wins": 0})
    # "code" is the bot entered for the next battle; "tested" is whatever
    # the student test-drove last (it goes back in their editor). Saves from
    # before this kept only "code", which was always entered.
    for key, value in (("tested", entry["code"]), ("entered_at", None),
                       ("ok", True), ("error", None), ("kept_previous", False)):
        entry.setdefault(key, value)
    return entry


def cycles_color(p):
    """The student's own Light Cycles colour: the first one nobody has yet."""
    entry = cycles_entry(p)
    if "color" not in entry:
        used = [q["cycles"]["color"] for q in players.values()
                if "color" in q.get("cycles", {})]
        entry["color"] = next((c for c in CYCLE_COLORS if c not in used),
                              CYCLE_COLORS[len(used) % len(CYCLE_COLORS)])
    return entry["color"]


def cycles_entry_status(entry):
    return {k: entry[k] for k in ("code", "entered_at", "ok", "error",
                                  "kept_previous")}


def cycles_board():
    rows = [{**cycles_entry(p), "name": p["name"], "color": cycles_color(p)}
            for p in players.values() if cycles_entry(p)["code"].strip()]
    rows.sort(key=lambda x: (-x["points"], -x["wins"], x["name"].lower()))
    return [{k: row[k] for k in ("name", "color", "points", "rounds", "wins")}
            for row in rows]


def cycles_test(p, code, heats=None):
    """Race the student's bot against the house bots in every practice heat.
    The code they test is the bot they'll enter in the next battle. The
    server races the heats before taking the lock and passes them in."""
    code = str(code)[:cycles.MAX_CODE + 1]   # one more, so it can say "too long"
    entry = cycles_entry(p)
    heats = heats or cycles.practice(code, p["name"], cycles_color(p))
    # Code that can't even start (a syntax error, a crash at the top, no
    # steer()) never replaces a bot that works: breaking your code just
    # before a round shouldn't enter a cycle that crashes on the start line.
    error = next((h["bikes"][0]["cause"].replace("💥 code error: ", "")
                  for h in heats if h["bikes"][0]["died"] == 0), None)
    entry["tested"] = code
    if error and entry["ok"] and entry["code"].strip():
        entry.update(error=error, kept_previous=True)
    else:
        entry.update(code=code, entered_at=int(time.time()), ok=error is None,
                     error=error, kept_previous=False)
    places = [h["bikes"][0]["place"] for h in heats]
    lasted = [h["turns"] if h["bikes"][0]["died"] is None
              else h["bikes"][0]["died"] for h in heats]
    score = {"wins": places.count(1), "places": places, "lasted": lasted,
             "turns": sum(lasted)}
    best = entry["best"]
    new_best = best is None or (score["wins"], -sum(places), score["turns"]) > \
        (best["wins"], -sum(best["places"]), best["turns"])
    if new_best:
        entry["best"] = score
    for h in heats:
        for bike in h["bikes"][1:]:
            bike["prints"] = []   # the house bots' notes are just noise
    return {"heats": heats, "score": score, "best": entry["best"],
            "new_best": new_best, "board": cycles_board(),
            "entry": cycles_entry_status(entry)}


def cycles_battle():
    """Every student with a saved bot, one arena, last cycle riding wins.
    Each student scores a point for every cycle they outlast. The race runs
    outside `lock` so the rest of the class isn't frozen while it does, and
    only one battle runs at a time."""
    if not cycles_battle_lock.acquire(blocking=False):
        return {"error": "A round is already running — wait for it to finish."}
    try:
        with lock:
            racers = [p for p in players.values()
                      if cycles_entry(p)["code"].strip()]
            entries = []
            for p in racers:
                # Keep everyone's own colour, unless someone in this race
                # already has it: then the first colour still free.
                taken = [e["color"] for e in entries]
                color = cycles_color(p)
                if color in taken:
                    color = next((c for c in CYCLE_COLORS if c not in taken), color)
                entries.append({"key": p["id"], "name": p["name"], "color": color,
                                "code": cycles_entry(p)["code"]})
        if not racers:
            return {"error": "No bots entered yet. Students enter by pressing "
                             "Test drive on /cycles."}
        grid, starts = cycles.royale_arena(len(racers), random.randrange(10 ** 6))
        result = cycles.run_match(entries, grid, starts)
        with lock:
            for p, bike in zip(racers, result["bikes"]):
                entry = cycles_entry(p)
                entry["points"] += bike["outlasted"]
                entry["rounds"] += 1
                if bike["place"] == 1 and len(racers) > 1:
                    entry["wins"] += 1
            cycles_round["number"] += 1
            result["round"] = cycles_round["number"]
            cycles_round["last"] = result
            return cycles_replay(None)
    finally:
        cycles_battle_lock.release()


def cycles_replay(p):
    """The last battle, with only this student's own print() output."""
    last = cycles_round["last"]
    if not last:
        return {"replay": None, "board": cycles_board()}
    bikes = [dict(b, prints=b["prints"] if p and b["key"] == p["id"] else [])
             for b in last["bikes"]]
    return {"replay": dict(last, bikes=bikes), "board": cycles_board()}


def cycles_summary(p):
    """For the admin page: the student's best test drive and whether the bot
    entered for the next battle works. None until their first test drive."""
    entry = p.get("cycles")   # read only: don't start an entry for them
    if not entry or not entry["code"].strip():
        return None
    return {"best": entry["best"], "points": entry["points"],
            "color": entry.get("color"), "ok": entry.get("ok", True),
            "kept_previous": entry.get("kept_previous", False)}


def cycles_state(p):
    entry = cycles_entry(p)
    return {"you": {"name": p["name"], "color": cycles_color(p)},
            "code": entry["tested"], "best": entry["best"],
            "points": entry["points"], "board": cycles_board(),
            "round": cycles_round["number"],
            "entry": cycles_entry_status(entry)}


# ---------------------------------------------------------------------------
# Strange Planet (/planet): every zone hides one physics rule. The planets live
# in planet.py; this is the classroom side — progress, stars, badges, the rover
# garage, class records and the class star meter, hints, saved functions,
# and the teacher's overview at /planet/teacher.
#
# Every reward is for coding: stars for reaching, for a site's challenge and
# for compact code; badges for first loops, functions, fixed bugs and grit.
# Nothing is random and nothing is taken away.
# ---------------------------------------------------------------------------
SCOUT_MAX = 150     # hand-driven moves in one scouting trip: enough to drive any site
# What scouting can do besides drive and wait, once a site has it in code:
# "jump:east" is jump("east"), "drill:north" is drill("north"), "knock:north"
# is knock("north").
SCOUT_ACTS = ("jump", "drill", "knock")
FUNCTIONS_MAX = 12  # saved functions one student keeps
PLAY_GAP = 20       # seconds between a page's pings that still count as playing
FUNCTION_MAX = 1500 # characters in one saved function
planet_feed = []    # the class's recent moments, newest last, for the projector
# Every transmit, newest last, with its route: the teacher's live stage and
# the projector replay them. Kept in memory only.
planet_runs = []
RUNS_KEPT = 30
RUN_PATH_MAX = 400   # frames of a route kept for the replay
RUN_MARKS = ("d", "p", "g", "m", "x", "fl", "k", "sun")   # frame fields the class replay draws
# The latest farm days, newest last: the projector plays one when nothing else
# is on. Kept in memory only, and sent only while fresh.
farm_days = []
FARM_DAYS_KEPT = 4
FARM_DAY_FRESH = 60   # seconds a farm day stays worth showing
# What the teacher can put on every student's screen, by name. A page shows a
# new one once, on its next ping.
TEACHER_NOTICES = {"eyes": ("👀", "Eyes on your teacher, please!", "Stop typing and look up."),
                   "five": ("⏰", "Five minutes left", "Finish what you're doing. Your code is saved."),
                   "stop": ("👋", "Time to stop for today", "Well done! Everything you did is saved.")}
planet_notice = {"n": 0, "what": "", "at": 0, "icon": "", "title": "", "text": ""}
# 🏁 The class race on /planet/race: each student's quickest win on the class
# challenge, by student id. Memory only, and it lasts until a new challenge is
# picked, so the teacher can end the challenge and still run the race.
planet_race = {"key": None, "runs": {}, "on_board": False}
# 🎲 The teacher's spinner: it lands on one student in the room, and nobody
# gets a second turn until everyone has had one.
planet_spin = {"n": 0, "id": "", "had": []}
# One student's code the teacher put on the class screen, without their name,
# to talk about together; None when nothing is shown.
planet_spotlight = [None]
# Class settings the teacher picks. blanks: "📋 Use as code" leaves a few
# words for the student to finish (off: the scouted code comes out whole).
# easy: for a younger class, classmates' names and Skip come sooner.
# coach: those words are typed letter by letter on every site, with the
# right key shown and only the right letter going in.
# halloween: Halloween night is out (for the students the teacher invites).
# warmup: the ✍️ type-it-first warm-up covers the editor before a new idea (off: straight to the code).
planet_levels = {}    # the class's own levels, by key: see maker_save
planet_class_settings = {"blanks": True, "easy": False, "coach": False, "halloween": True, "sound": False, "warmup": False, "maker": False, "maker_next": 1, "challenge": None,
                         "farm": False,     # the 🌱 Rover Farm is open (see planet_farm.py)
                         "together": True,  # 🙌 Build it together is offered after many misses
                         "team_wins": [],   # Team Mission levels the class finished: trophies in the lounge
                         "team_best": {}}   # the class's best time on each of them, in seconds
# The mystery gifts on the main route. The practice zones' gifts are extra, for
# a younger class, so Treasure Hunter doesn't wait on them.
MAIN_GIFTS = [k for k in planet.GIFT_SQUARES if k in planet.SITE_ORDER]

# Badges: (icon, name, how to earn it). Zone masters are added below.
PLANET_BADGES = {
    "first": ("🛰", "First Contact", "Complete your first mission"),
    "loop": ("🔁", "Loop Pilot", "Complete a mission using a for loop"),
    "while": ("👀", "Sensor Driver", "Complete a mission using a while loop"),
    "if": ("🔀", "Decision Maker", "Complete a mission using an if"),
    "def": ("🧩", "Architect", "Complete a mission using a function you made"),
    "print": ("🔬", "Scientist", "Complete a mission with print() in your code"),
    "variable": ("🏷", "Name Giver", "Complete a mission with a variable you use"),
    "fixer": ("🐛", "Bug Squasher", "Fix a code error, then complete the mission"),
    "grit": ("💪", "Never Give Up", "Complete a mission after 5 different tries that didn't"),
    "triple": ("🌟", "Triple Star", "Earn all three stars in one run"),
    "compact": ("✂️", "Minimalist", "Earn the compact star on 5 sites"),
    "crystals": ("💎", "Crystal Hunter", "Collect every crystal on 4 sites"),
    "record": ("🏆", "Record Breaker", "Beat a class record"),
    "hopper": ("🪐", "Planet Hopper", "Reach all 5 Uncharted planets in one run"),
    "hunter": ("🎁", "Treasure Hunter", f"Find all {len(MAIN_GIFTS)} mystery gifts"),
    "sharp": ("🎯", "Sharpshooter", "Complete 5 sites on your first transmit"),
    "daily": ("🏆", "Mission Day", "Finish all three of a day's missions"),
    "artist": ("🎨", "Pixel Artist", "Paint your own rover in the Paint Shop, with a loop"),
    "maker": ("🛠", "Level Maker", "Beat your own level, so the class can play it"),
    "fans": ("🎪", "Crowd Pleaser", "3 classmates beat a level you made"),
    "tester": ("🧭", "Level Tester", "Beat 3 levels your classmates made"),
}

# Today's missions: three small goals a day, the same for the whole class (so
# "did you get today's?" works across the room). One is about progress, two
# about using an idea, and every one can be done on a site already solved,
# except a first try.
MISSIONS = {
    "stars": ("⭐", "Earn 3 new stars", 3),
    "sites": ("🗺", "Complete missions on 2 different sites", 2),
    "first": ("🎯", "Clear a site on your first try", 1),
    "loop": ("🔁", "Complete a mission using a for loop", 1),
    "while": ("👀", "Complete a mission using a while loop", 1),
    "if": ("🔀", "Complete a mission using an if", 1),
    "def": ("🧩", "Complete a mission with a function you made", 1),
    "print": ("🔬", "Complete a mission with print() in your code", 1),
    "triple": ("🌟", "Get all three stars in one run", 1),
    "fixer": ("🐛", "Fix a code error, then complete the mission", 1),
}
PROGRESS_MISSIONS = ("stars", "sites", "first")


def todays_missions(day=None):
    """(day, [three mission keys]) for today, or for `day` ("YYYY-MM-DD")."""
    day = day or time.strftime("%Y-%m-%d")
    rng = random.Random(day)
    skills = [k for k in MISSIONS if k not in PROGRESS_MISSIONS]
    return day, [rng.choice(PROGRESS_MISSIONS)] + rng.sample(skills, 2)


IDEA_MISSIONS = {"loop": r"\bfor\b", "while": r"\bwhile\b", "if": r"\bif\b", "def": r"\bdef\b"}


def can_do(entry, key, site):
    """Can this student do a skill mission today? An idea they've won with, or
    the one their zone is teaching; a mission for three stars only where a
    level has three. (A while-and-if day used to leave the practice parks with
    two missions nobody there could do: on Nov 20 no one got past 1 of 3.)"""
    zone = planet.find_site(site)[1]
    if key in IDEA_MISSIONS:
        return key in entry["badges"] or any(
            re.search(IDEA_MISSIONS[key], x.get("reference") or "") for x in zone["sites"])
    if key == "triple":
        return planet.stars_max(planet.find_site(site)[2]) == 3
    return True   # print, fixer: anyone can, anywhere


def missions_today(entry):
    """This student's progress on today's missions, starting the day afresh.
    The class shares the day's missions; one this student can't do yet is
    swapped, once at the start of their day, for one they can."""
    day, keys = todays_missions()
    if entry.get("today", {}).get("day") != day:
        entry["today"] = {"day": day, "progress": {}, "sites": []}
    today = entry["today"]
    if "keys" not in today:
        site = (entry.get("now") or {}).get("site") or ("p1" if planet_class_settings["easy"] else "1a")
        if not planet.find_site(site):
            site = "1a"
        spare = [k for k in MISSIONS if k not in keys and can_do(entry, k, site)]
        random.Random(day).shuffle(spare)
        today["keys"] = [k if k in PROGRESS_MISSIONS or can_do(entry, k, site) else spare.pop(0)
                         for k in keys]
    return today["keys"], today


def missions_view(entry):
    keys, today = missions_today(entry)
    return {"day": today["day"], "trophies": entry.get("trophies", 0),
            "list": [{"key": k, "icon": MISSIONS[k][0], "text": MISSIONS[k][1],
                      "need": MISSIONS[k][2], "have": min(MISSIONS[k][2], today["progress"].get(k, 0))}
                     for k in keys]}
for _zone in planet.ZONES[:-1]:
    PLANET_BADGES["master_" + _zone["key"]] = (
        "🏅", f"{_zone['name']} Master", f"Earn all {3 * len(_zone['sites'])} stars in {_zone['name']}")

# The rover garage. Paint, toppers, trails and the look of the whole map
# unlock with your stars; the class unlocks the last paints together on the
# class star meter; and a few are only found as mystery gifts on the map
# ("find" names the site, see planet.GIFT_SQUARES). Keys are unique across slots.
GARAGE = [
    {"slot": "paint", "key": "bone", "name": "Moonstone", "stars": 0},
    {"slot": "paint", "key": "coral", "name": "Coral", "stars": 3},
    {"slot": "paint", "key": "mint", "name": "Mint", "stars": 8},
    {"slot": "paint", "key": "galaxy", "name": "Galaxy", "stars": 12},
    {"slot": "paint", "key": "sky", "name": "Sky", "stars": 15},
    {"slot": "paint", "key": "lava", "name": "Lava", "stars": 22},
    {"slot": "paint", "key": "gold", "name": "Gold", "stars": 30},
    {"slot": "paint", "key": "crewmate", "name": "Crewmate", "stars": 28},
    {"slot": "paint", "key": "pizza", "name": "Pizza", "stars": 38},
    {"slot": "paint", "key": "rgb", "name": "RGB Gamer", "stars": 50},
    {"slot": "paint", "key": "grass", "name": "Grass Block", "find": "1a"},
    {"slot": "paint", "key": "diamond", "name": "Diamond", "find": "2b"},
    {"slot": "paint", "key": "tnt", "name": "TNT", "find": "4c"},
    {"slot": "paint", "key": "copper", "name": "Copper", "find": "10b"},
    {"slot": "paint", "key": "racer", "name": "Sunset Racer", "find": "12b"},
    {"slot": "paint", "key": "granite", "name": "Granite", "find": "13b"},
    {"slot": "paint", "key": "laser", "name": "Laser Red", "find": "14b"},
    {"slot": "paint", "key": "cardboard", "name": "Cardboard Box", "find": "15b"},
    {"slot": "paint", "key": "trailblazer", "name": "Trailblazer", "find": "16b"},
    {"slot": "pet", "key": "chick", "name": "Baby chick", "find": "p2"},
    {"slot": "topper", "key": "daisy", "name": "Daisy", "find": "p10"},
    {"slot": "paint", "key": "frosty", "name": "Frosty", "find": "p17"},
    {"slot": "glow", "key": "portalglow", "name": "Portal swirl", "find": "p26"},
    {"slot": "pet", "key": "froggy", "name": "Froggy", "find": "p34"},
    {"slot": "paint", "key": "pebbles", "name": "Pebble Path", "find": "p66"},
    {"slot": "paint", "key": "rollinghills", "name": "Rolling Hills", "find": "p73"},
    {"slot": "paint", "key": "playmat", "name": "Play Mat", "find": "p83"},
    {"slot": "topper", "key": "binoculars", "name": "Binoculars", "find": "p43"},
    {"slot": "pet", "key": "owl", "name": "Wise owl", "find": "p47"},
    {"slot": "paint", "key": "chalkboard", "name": "Chalkboard", "find": "p54"},
    {"slot": "paint", "key": "graphpaper", "name": "Graph Paper", "find": "p60"},
    {"slot": "paint", "key": "aurora", "name": "Aurora", "class": 30},
    {"slot": "paint", "key": "nebula", "name": "Nebula", "class": 90},
    {"slot": "paint", "key": "supernova", "name": "Supernova", "class": 180},
    {"slot": "paint", "key": "ocean", "name": "Ocean", "stars": 65},
    {"slot": "paint", "key": "chrome", "name": "Chrome", "stars": 95},
    {"slot": "paint", "key": "holo", "name": "Hologram", "stars": 140},
    {"slot": "paint", "key": "comet", "name": "Comet", "class": 300},
    {"slot": "paint", "key": "legend", "name": "Legendary", "class": 2400},
    {"slot": "paint", "key": "matrix", "name": "Code Rain", "stars": 48},
    {"slot": "paint", "key": "lavalamp", "name": "Lava Lamp", "stars": 62},
    {"slot": "paint", "key": "glitch", "name": "Glitch", "stars": 80},
    {"slot": "paint", "key": "plasma", "name": "Plasma Storm", "stars": 112},
    {"slot": "topper", "key": "none", "name": "Antenna", "stars": 0},
    {"slot": "topper", "key": "flag", "name": "Flag", "stars": 5},
    {"slot": "topper", "key": "party", "name": "Party hat", "stars": 9},
    {"slot": "topper", "key": "dish", "name": "Radar dish", "stars": 12},
    {"slot": "topper", "key": "cat", "name": "Cat ears", "stars": 17},
    {"slot": "topper", "key": "light", "name": "Beacon light", "stars": 20},
    {"slot": "topper", "key": "wizard", "name": "Wizard hat", "stars": 27},
    {"slot": "topper", "key": "shark", "name": "Shark fin", "stars": 35},
    {"slot": "topper", "key": "crown", "name": "Crown", "stars": 40},
    {"slot": "topper", "key": "pumpkin", "name": "Pumpkin", "stars": 55},
    {"slot": "topper", "key": "propeller", "name": "Propeller cap", "find": "3b"},
    {"slot": "topper", "key": "sword", "name": "Pixel sword", "find": "7b"},
    {"slot": "topper", "key": "headphones", "name": "Headphones", "stars": 70},
    {"slot": "topper", "key": "halo", "name": "Halo", "stars": 105},
    {"slot": "topper", "key": "rocket", "name": "Rocket", "stars": 150},
    {"slot": "topper", "key": "ufo", "name": "UFO", "class": 1600},
    {"slot": "topper", "key": "medal", "name": "Gold medal", "trophies": 3},
    {"slot": "trail", "key": "tracks", "name": "Tracks", "stars": 0},
    {"slot": "trail", "key": "dust", "name": "Dust", "stars": 10},
    {"slot": "trail", "key": "hearts", "name": "Hearts", "stars": 18},
    {"slot": "trail", "key": "sparkle", "name": "Sparkle", "stars": 25},
    {"slot": "trail", "key": "paws", "name": "Paw prints", "stars": 32},
    {"slot": "trail", "key": "slime", "name": "Slime", "stars": 42},
    {"slot": "trail", "key": "rainbow", "name": "Rainbow", "stars": 45},
    {"slot": "trail", "key": "pixels", "name": "Pixel blocks", "stars": 60},
    {"slot": "trail", "key": "fire", "name": "Fire", "find": "5b"},
    {"slot": "trail", "key": "notes", "name": "Music notes", "stars": 85},
    {"slot": "trail", "key": "stars", "name": "Star dust", "stars": 130},
    {"slot": "trail", "key": "fireworks", "name": "Fireworks", "class": 1000},
    {"slot": "world", "key": "planet", "name": "Strange Planet", "stars": 0},
    {"slot": "world", "key": "moon", "name": "Moon", "stars": 6},
    {"slot": "world", "key": "snow", "name": "Snow Day", "stars": 14},
    {"slot": "world", "key": "candy", "name": "Candy Land", "stars": 24},
    {"slot": "world", "key": "volcano", "name": "Volcano", "stars": 34},
    {"slot": "world", "key": "space", "name": "Deep Space", "stars": 46},
    {"slot": "world", "key": "neon", "name": "Neon Grid", "find": "6a"},
    {"slot": "world", "key": "blocky", "name": "Blocky World", "find": "8b"},
    {"slot": "world", "key": "factory", "name": "Old Factory", "find": "9b"},
    {"slot": "world", "key": "sandstone", "name": "Sandstone", "find": "11b"},
    {"slot": "world", "key": "jungle", "name": "Jungle", "stars": 78},
    {"slot": "world", "key": "clouds", "name": "Cloud Kingdom", "stars": 118},
    {"slot": "world", "key": "starry", "name": "Starry Night", "class": 600},
    # What the rover does at the beacon. Some are earned with a badge.
    {"slot": "dance", "key": "spin", "name": "Hop & spin", "stars": 0},
    {"slot": "dance", "key": "wiggle", "name": "Happy wiggle", "stars": 16},
    {"slot": "dance", "key": "moonwalk", "name": "Moonwalk", "stars": 40},
    {"slot": "dance", "key": "firework", "name": "Firework", "stars": 75},
    {"slot": "dance", "key": "flip", "name": "Backflip", "badge": "triple"},
    {"slot": "dance", "key": "zoomies", "name": "Zoomies", "badge": "grit"},
    {"slot": "dance", "key": "disco", "name": "Disco spin", "trophies": 1},
    # A light under the rover.
    {"slot": "glow", "key": "noglow", "name": "No glow", "stars": 0},
    {"slot": "glow", "key": "mintglow", "name": "Neon Mint", "stars": 4},
    {"slot": "glow", "key": "pinkglow", "name": "Hot Pink", "stars": 11},
    {"slot": "glow", "key": "iceglow", "name": "Ice Blue", "stars": 21},
    {"slot": "glow", "key": "rainbowglow", "name": "Rainbow Pulse", "stars": 33},
    {"slot": "glow", "key": "plasmaring", "name": "Plasma Ring", "stars": 57},
    {"slot": "glow", "key": "afterburner", "name": "Afterburner", "stars": 90},
    {"slot": "glow", "key": "aura", "name": "Shadow Aura", "stars": 120},
    # A sidekick that floats along behind the rover.
    {"slot": "pet", "key": "nopet", "name": "Just me", "stars": 0},
    {"slot": "pet", "key": "verity", "name": "Verity", "stars": 13},
    {"slot": "pet", "key": "drone", "name": "Drone", "stars": 7},
    {"slot": "pet", "key": "duck", "name": "Rubber duck", "trophies": 2},
    {"slot": "pet", "key": "spacecat", "name": "Space cat", "stars": 26},
    {"slot": "pet", "key": "minicrew", "name": "Mini crewmate", "stars": 36},
    {"slot": "pet", "key": "ghost", "name": "Ghost", "stars": 44},
    {"slot": "pet", "key": "jelly", "name": "Space jelly", "stars": 66},
    {"slot": "pet", "key": "robodog", "name": "Robo dog", "stars": 82},
    {"slot": "pet", "key": "dragon", "name": "Baby dragon", "stars": 115},
    {"slot": "pet", "key": "falsity", "name": "Falsity", "stars": 16},
    {"slot": "pet", "key": "cruelty", "name": "Cruelty", "stars": 32},
    {"slot": "pet", "key": "lovity", "name": "Lovity", "stars": 125},   # the rarest pet of all
    # What the rover says when it's clicked, and at the beacon.
    {"slot": "horn", "key": "beep", "name": "Beep boop", "stars": 0},
    {"slot": "horn", "key": "honk", "name": "Honk", "stars": 6},
    {"slot": "horn", "key": "quack", "name": "Quack", "stars": 9},
    {"slot": "horn", "key": "pew", "name": "Laser pew", "stars": 19},
    {"slot": "horn", "key": "moo", "name": "Moo", "stars": 31},
    {"slot": "horn", "key": "airhorn", "name": "Air horn", "stars": 50},
    {"slot": "horn", "key": "fanfare", "name": "Fanfare", "stars": 72},
    {"slot": "horn", "key": "icecream", "name": "Ice cream van", "stars": 100},
    # The packs in STRANGE_PLANET_SKINS.md. A few come from the code
    # challenges: badges for one coding trick each (CHALLENGE_BADGES).
    {"slot": "paint", "key": "creeper", "name": "Creeper", "badge": "hiss"},
    {"slot": "horn", "key": "hiss", "name": "Hiss… BOOM", "badge": "hiss"},
    {"slot": "dance", "key": "kaboom", "name": "Kaboom", "stars": 48},
    {"slot": "pet", "key": "minicreeper", "name": "Mini creeper", "stars": 77},
    {"slot": "world", "key": "deepcave", "name": "Deep Cave", "stars": 92},
    {"slot": "world", "key": "nether", "name": "Nether", "stars": 125},
    {"slot": "paint", "key": "skeleton", "name": "Skeleton", "stars": 52},
    {"slot": "paint", "key": "zombie", "name": "Zombie", "stars": 34},
    {"slot": "pet", "key": "bat", "name": "Bat", "stars": 8},
    {"slot": "glow", "key": "jacko", "name": "Jack-o'-lantern", "stars": 14},
    {"slot": "world", "key": "haunted", "name": "Haunted", "stars": 41},
    {"slot": "horn", "key": "spooky", "name": "Spooky ghost", "stars": 17},
    {"slot": "paint", "key": "ninja", "name": "Ninja", "stars": 74},
    {"slot": "topper", "key": "ninjaband", "name": "Ninja headband", "stars": 58},
    {"slot": "trail", "key": "clones", "name": "Shadow clones", "badge": "nested"},
    {"slot": "dance", "key": "smokebomb", "name": "Smoke bomb", "badge": "fan"},
    {"slot": "paint", "key": "dino", "name": "Dino scales", "stars": 44},
    {"slot": "pet", "key": "trex", "name": "Mini T. rex", "stars": 54},
    {"slot": "horn", "key": "roar", "name": "Dino roar", "stars": 43},
    {"slot": "world", "key": "jurassic", "name": "Jurassic", "stars": 56},
    {"slot": "paint", "key": "storm", "name": "Thunderstorm", "stars": 88},
    {"slot": "trail", "key": "lightning", "name": "Lightning", "stars": 53},
    {"slot": "glow", "key": "electric", "name": "Electric", "stars": 68},
    {"slot": "dance", "key": "tornado", "name": "Tornado", "stars": 84},
    {"slot": "paint", "key": "cottoncandy", "name": "Cotton Candy", "stars": 16},
    {"slot": "topper", "key": "unicorn", "name": "Unicorn horn", "stars": 31},
    {"slot": "topper", "key": "wings", "name": "Wings", "badge": "kangaroo"},
    {"slot": "pet", "key": "axolotl", "name": "Axolotl", "stars": 21},
    {"slot": "pet", "key": "penguin", "name": "Penguin", "stars": 39},
    {"slot": "paint", "key": "camo", "name": "Camo", "stars": 10},
    {"slot": "paint", "key": "watermelon", "name": "Watermelon", "stars": 20},
    {"slot": "paint", "key": "tiger", "name": "Tiger", "stars": 26},
    {"slot": "topper", "key": "police", "name": "Police lights", "stars": 23},
    {"slot": "topper", "key": "viking", "name": "Viking helmet", "stars": 47},
    {"slot": "topper", "key": "mohawk", "name": "Rainbow mohawk", "stars": 64},
    {"slot": "pet", "key": "slimecube", "name": "Slime cube", "stars": 29},
    {"slot": "glow", "key": "toxic", "name": "Toxic", "stars": 37},
    {"slot": "glow", "key": "blackhole", "name": "Black hole", "stars": 135},
    {"slot": "trail", "key": "coins", "name": "Gold coins", "stars": 36},
    {"slot": "trail", "key": "bubbles", "name": "Bubbles", "stars": 12},
    {"slot": "world", "key": "underwater", "name": "Under the Sea", "stars": 72},
    {"slot": "dance", "key": "pogo", "name": "Pogo bounce", "stars": 27},
    {"slot": "horn", "key": "weewoo", "name": "Wee-woo", "stars": 33},
    {"slot": "horn", "key": "boom", "name": "Dramatic boom", "stars": 61},
    # Batch 3: animal prints, the Speedway, snacks and a robot. Many come from
    # the coding badges every class earns, so they don't wait on stars.
    {"slot": "paint", "key": "cow", "name": "Cow", "badge": "moo"},
    {"slot": "paint", "key": "ladybug", "name": "Ladybug", "badge": "fixer"},
    {"slot": "paint", "key": "cheetah", "name": "Cheetah", "badge": "loop"},
    {"slot": "paint", "key": "zebra", "name": "Zebra", "badge": "if"},
    {"slot": "paint", "key": "robot", "name": "Robot", "badge": "while"},
    {"slot": "paint", "key": "racecar", "name": "Race Car", "badge": "record"},
    {"slot": "pet", "key": "bunny", "name": "Bunny", "stars": 2},
    {"slot": "paint", "key": "banana", "name": "Banana", "stars": 5},
    {"slot": "paint", "key": "panda", "name": "Panda", "stars": 13},
    {"slot": "paint", "key": "firetruck", "name": "Fire Truck", "stars": 19},
    {"slot": "topper", "key": "donut", "name": "Donut", "stars": 22},
    {"slot": "pet", "key": "buzzy", "name": "Buzzy bee", "stars": 28},
    {"slot": "paint", "key": "bumblebee", "name": "Bumblebee", "stars": 32},
    {"slot": "paint", "key": "hotrod", "name": "Hot Rod", "stars": 46},
    {"slot": "paint", "key": "sharkbite", "name": "Shark Bite", "stars": 58},
    {"slot": "paint", "key": "armor", "name": "Diamond Armor", "stars": 100},
    {"slot": "paint", "key": "aiden", "name": "Aiden", "stars": 0},
    # What the rover drives on.
    {"slot": "wheels", "key": "std", "name": "Rover wheels", "stars": 0},
    # Skins batch 2 (branch planet-skins): the pieces the garage didn't have yet.
    {"slot": "paint", "key": "mecha", "name": "Mecha", "stars": 60},     # levels up: Mk II at 100 stars, Mk III at 140
    {"slot": "glow", "key": "confetti", "name": "Confetti", "stars": 45},
    {"slot": "pet", "key": "hamster", "name": "Hamster ball", "stars": 25},
    {"slot": "pet", "key": "puppy", "name": "Puppy", "stars": 4},
    {"slot": "topper", "key": "flowercrown", "name": "Flower crown", "stars": 8},
    {"slot": "wheels", "key": "skates", "name": "Ice skates", "stars": 30},
    {"slot": "dance", "key": "cannon", "name": "Confetti cannon", "stars": 70},
    {"slot": "wheels", "key": "rocketboots", "name": "Rocket boots", "badge": "master_hops", "legend": True},
    {"slot": "paint", "key": "goldrush", "name": "Gold Rush", "badge": "master_cargo", "legend": True},
    {"slot": "pet", "key": "galaxydragon", "name": "Galaxy dragon", "badge": "master_tour", "legend": True},
    {"slot": "wheels", "key": "monster", "name": "Monster tyres", "stars": 4},
    {"slot": "wheels", "key": "glowrims", "name": "Neon wheels", "stars": 12},
    {"slot": "wheels", "key": "pixelwheels", "name": "Block wheels", "stars": 20},
    {"slot": "wheels", "key": "flamerims", "name": "Flame wheels", "stars": 30},
    {"slot": "wheels", "key": "treads", "name": "Tank treads", "stars": 40},
    {"slot": "wheels", "key": "hover", "name": "Hover pads", "stars": 52},
    {"slot": "wheels", "key": "goldrims", "name": "Gold rims", "badge": "sharp"},
    {"slot": "wheels", "key": "rainbowwheels", "name": "Rainbow wheels", "stars": 85},
    {"slot": "wheels", "key": "portalwheels", "name": "Portal wheels", "badge": "master_portals", "legend": True},
    # A zone's Master badge (every star in it) earns a legendary.
    {"slot": "topper", "key": "captain", "name": "Star Captain hat", "badge": "master_landing", "legend": True},
    {"slot": "topper", "key": "frostcrown", "name": "Frost Crown", "badge": "master_ice", "legend": True},
    {"slot": "topper", "key": "cape", "name": "Hero cape", "badge": "master_wind", "legend": True},
    {"slot": "topper", "key": "lasereyes", "name": "Laser eyes", "badge": "master_laser", "legend": True},
    {"slot": "paint", "key": "goldtruck", "name": "Gold Truck", "badge": "master_cargo", "legend": True},
    # 🚀 Star Voyage rewards.
    {"slot": "paint", "key": "splatter", "name": "Paint Splatter", "badge": "v_painter"},
    {"slot": "pet", "key": "butterfly", "name": "Butterfly", "badge": "v_zoo"},
    {"slot": "topper", "key": "beret", "name": "Artist's beret", "badge": "v_studio", "legend": True},
    {"slot": "trail", "key": "brushstrokes", "name": "Brush strokes", "badge": "v_murals", "legend": True},
    # The meme shelf: the Six Seven set, snacks, the GOAT, and silly sounds.
    {"slot": "horn", "key": "sixsevenhorn", "name": "Siiix seven!", "stars": 6},
    {"slot": "trail", "key": "nums67", "name": "6 7 6 7", "stars": 7},
    {"slot": "paint", "key": "sixseven", "name": "Six Seven", "stars": 67},
    {"slot": "dance", "key": "sixsevendance", "name": "Six seven", "badge": "sixseven"},
    {"slot": "pet", "key": "petrock", "name": "Pet rock", "stars": 1},
    {"slot": "topper", "key": "cone", "name": "Traffic cone", "stars": 7},
    {"slot": "wheels", "key": "cheesewheels", "name": "Cheese wheels", "stars": 9},
    {"slot": "horn", "key": "bonk", "name": "Bonk", "stars": 10},
    {"slot": "topper", "key": "nocap", "name": "No cap", "stars": 11},
    {"slot": "horn", "key": "womp", "name": "Womp womp", "stars": 14},
    {"slot": "paint", "key": "hotdog", "name": "Hot Dog", "stars": 15},
    {"slot": "world", "key": "cheesemoon", "name": "Cheese Moon", "stars": 18},
    {"slot": "dance", "key": "floss", "name": "Floss", "stars": 22},
    {"slot": "pet", "key": "capy", "name": "Capybara", "stars": 23},
    {"slot": "horn", "key": "bruh", "name": "Bruh", "stars": 25},
    {"slot": "paint", "key": "loading", "name": "Loading…", "stars": 29},
    {"slot": "pet", "key": "nugget", "name": "Lil Nugget", "stars": 30},
    {"slot": "topper", "key": "shades", "name": "Pixel shades", "stars": 37},
    {"slot": "wheels", "key": "sneakers", "name": "Sneakers", "stars": 38},
    {"slot": "world", "key": "lavafloor", "name": "The Floor is Lava", "stars": 39},
    {"slot": "paint", "key": "sideeye", "name": "Side Eye", "stars": 42},
    {"slot": "topper", "key": "goldchain", "name": "Gold chain", "stars": 45},
    {"slot": "pet", "key": "moai", "name": "Stone Head", "stars": 49},
    {"slot": "trail", "key": "lol", "name": "LOL", "stars": 51},
    {"slot": "dance", "key": "ragequit", "name": "Rage quit", "stars": 63},
    {"slot": "paint", "key": "missing", "name": "Missing Texture", "stars": 70},
    {"slot": "glow", "key": "aura1000", "name": "+1000 Aura", "stars": 77},
    {"slot": "pet", "key": "goat", "name": "The GOAT", "stars": 99},
    # The Paint Shop: a paint the student codes themselves (look["art"]).
    {"slot": "paint", "key": "mine", "name": "My paint", "shop": True},
]
GARAGE_SLOTS = ("paint", "topper", "wheels", "trail", "world", "dance", "glow", "pet", "horn")

# The code challenges: one coding trick each, any site, on a run that gets
# there. See challenge_badges().
CHALLENGE_BADGES = {
    "hiss": ("🐍", "Sssneaky", 'Complete a mission with print("sssss") in your code'),
    "nested": ("🌀", "Loopception", "Complete a mission with a loop inside a loop"),
    "kangaroo": ("🦘", "Kangaroo", "Jump 10 times in a run that completes its mission"),
    "fan": ("📣", "Function Fan", "Complete a mission calling a function you made 3 times (a call inside a loop counts)"),
    "moo": ("🐄", "Moo-ver", 'Complete a mission with print("moo") in your code'),
    "sixseven": ("🤷", "Six Seven", 'Complete a mission with print("six seven") or print(67) in your code'),
}
# What a print() has to say for a challenge: print("sssss") is a hiss.
PRINT_CHALLENGES = {"sss": "hiss", "moo": "moo", "67": "sixseven", "6 7": "sixseven", "six seven": "sixseven"}
PLANET_BADGES.update(CHALLENGE_BADGES)

# Halloween night (planet.HALLOWEEN_ZONES): a limited-time event. The
# teacher invites the students it's for (halloween_on), and while
# it's on they go trick-or-treating for candy. Candy counts the best run on
# each site that didn't end in a BOO (a spooked rover drops its bag), and
# fills the candy road: garage items that are only out for Halloween, with
# badges of their own. Whatever a student earns stays theirs after the
# event closes; what they haven't earned disappears with it.
HALLOWEEN_BADGES = {
    "h_knock": ("🚪", "Knock Knock", "Trick-or-treat at your first lit house"),
    "h_boo": ("😱", "Boo'd!", "Get spooked by a ghost or a haunted house"),
    "h_detector": ("🔦", "Haunt Detector", 'Complete a Halloween mission with  if look(...) == "house"'),
    "h_dodger": ("🦇", "Ghost Dodger", "Get past the ghosts on Ghost Crossing or Ghost Parade"),
    "h_boo_print": ("📣", "Say Boo", 'Complete a Halloween mission with print("boo") in your code'),
    "h_mansion": ("🏚", "Mansion Master", "Complete the Haunted Mansion"),
    "h_witch": ("🧙", "Witch's Apprentice", "Tell the witch the right candy count at her party (H14)"),
    "h_king": ("🎃", "Pumpkin King", "Earn every star of Halloween night"),
}
PLANET_BADGES.update(HALLOWEEN_BADGES)
# 🚀 Star Voyage: one for each zone, and a garage reward for each (in GARAGE).
VOYAGE_BADGES = {
    "v_painter": ("🎨", "Planet Painter", "Paint every picture on Paint Planet"),
    "v_zoo": ("🦋", "Zookeeper", "Paint every animal in the Picture Zoo"),
    "v_studio": ("🖌", "Pattern Master", "Earn every star in Pattern Studio"),
    "v_murals": ("🔍", "Mystery Solver", "Earn every star in Mystery Murals"),
}
PLANET_BADGES.update(VOYAGE_BADGES)
# 🌱 The Rover Farm (planet_farm.py): earned there, shown with the rest.
FARM_BADGES = {
    "farm_first": ("🌱", "Green Wheels", "Pick your first crop on the Rover Farm"),
    "farm_auto": ("🚜", "Automator", "Pick 6 crops in one farm day with a loop"),
    "farm_gold": ("✨", "Golden Touch", "Pick a golden crop on the Rover Farm"),
    "farm_rich": ("💰", "Money Bags", "Earn 1,000 coins on the Rover Farm"),
    "farm_rock": ("🪨", "Rock Breaker", "Drill a meteor rock on the Rover Farm"),
    "farm_perfect": ("💯", "Perfect Day", "Farm a day on the Rover Farm with no tick wasted"),
    "farm_giant": ("🎃", "Giant Grower", "Grow a giant pumpkin on the Rover Farm"),
    "farm_team": ("🤖", "Teamwork", "Farm a day with two rovers on the Rover Farm"),
}
PLANET_BADGES.update(FARM_BADGES)
HALLOWEEN_GARAGE = [
    # The candy road: candy in the bag unlocks them, in this order. Every
    # mission done gets every one, whichever streets a student was dealt
    # (a test checks): the candy lying about only gets there sooner.
    {"slot": "topper", "key": "witchhat", "name": "Witch hat", "candy": 10},
    {"slot": "paint", "key": "candycorn", "name": "Candy Corn", "candy": 25},
    {"slot": "pet", "key": "blackcat", "name": "Black cat", "candy": 45},
    {"slot": "trail", "key": "candytrail", "name": "Candy trail", "candy": 60},
    {"slot": "wheels", "key": "pumpkinwheels", "name": "Pumpkin wheels", "candy": 80},
    {"slot": "paint", "key": "mummy", "name": "Mummy", "candy": 100},
    {"slot": "glow", "key": "spookyfog", "name": "Spooky fog", "candy": 120},
    {"slot": "world", "key": "graveyard", "name": "Graveyard", "candy": 140},
    {"slot": "paint", "key": "vampire", "name": "Vampire", "candy": 165},
    # Mystery gifts on Halloween night, and the Halloween badges.
    {"slot": "topper", "key": "candybucket", "name": "Candy bucket", "find": "h3"},
    {"slot": "pet", "key": "spider", "name": "Spider", "find": "h8"},
    {"slot": "horn", "key": "dingdong", "name": "Ding-dong", "badge": "h_knock"},
    {"slot": "horn", "key": "scream", "name": "Scream", "badge": "h_boo"},
    {"slot": "paint", "key": "ghostsheet", "name": "Ghost costume", "badge": "h_detector"},
    {"slot": "dance", "key": "zombieshuffle", "name": "Zombie shuffle", "badge": "h_dodger"},
    {"slot": "horn", "key": "cackle", "name": "Witch's cackle", "badge": "h_boo_print"},
    {"slot": "topper", "key": "tophat", "name": "Haunted top hat", "badge": "h_mansion"},
    {"slot": "pet", "key": "cauldron", "name": "Bubbling cauldron", "badge": "h_witch"},
    {"slot": "paint", "key": "jackolantern", "name": "Jack-o'-lantern", "badge": "h_king", "legend": True},
]
for _item in HALLOWEEN_GARAGE:
    _item["limited"] = "halloween"
GARAGE.extend(HALLOWEEN_GARAGE)
CANDY_ROAD = [i for i in HALLOWEEN_GARAGE if "candy" in i]


# How rare an item is, from how hard it is to get. Mystery gifts, badges and
# trophies are always epic.
RARITIES = ("common", "rare", "epic", "legendary")


def rarity(item):
    if "candy" in item:
        n = item["candy"]
        return "common" if n < 40 else "rare" if n < 100 else "epic" if n < 150 else "legendary"
    if "stars" in item:
        n = item["stars"]
        return "common" if n < 25 else "rare" if n < 60 else "epic" if n < 110 else "legendary"
    if "class" in item:
        n = item["class"]
        return "rare" if n < 100 else "epic" if n < 600 else "legendary"
    if "shop" in item or item.get("legend"):   # one of a kind, or a whole zone's stars
        return "legendary"
    return "epic"


for _item in GARAGE:
    _item["rarity"] = rarity(_item)
RARITY_OF = {(item["slot"], item["key"]): item["rarity"] for item in GARAGE}
GIFTS = {item["find"]: item for item in GARAGE if "find" in item}
CLASS_GOALS = sorted({item["class"] for item in GARAGE if "class" in item})
# What each class goal unlocks, in words, for the projector's meter.
CLASS_UNLOCKS = {item["class"]: f"{item['name']} {item['slot']}" for item in GARAGE if "class" in item}


# A title for every few stars, shown on the student's own screen only (the
# projector never shows who has more). The last one is every star there is.
RANKS = [(0, "🧑‍🚀", "Cadet"), (10, "🛰", "Rookie Pilot"), (25, "🚀", "Pilot"),
         (45, "🧭", "Navigator"), (70, "🔭", "Explorer"), (95, "🗺", "Pathfinder"),
         (120, "🎖", "Commander"), (145, "🌟", "Star Captain"),
         (3 * len(planet.SITE_ORDER), "👑", "Legend")]


def rank_for(stars):
    """The rank for this many stars, and the next one with the stars it needs."""
    i = max(k for k, (need, _, _) in enumerate(RANKS) if stars >= need)
    need, icon, name = RANKS[i]
    rank = {"icon": icon, "name": name, "level": i + 1}
    if i + 1 < len(RANKS):
        nxt = RANKS[i + 1]
        rank.update(next=nxt[2], next_icon=nxt[1], need=nxt[0] - stars,
                    progress=(stars - need) / (nxt[0] - need))
    return rank


def picks_left(entry):
    """Rewards still to pick: one for every rank reached after Cadet."""
    return rank_for(star_count(entry))["level"] - 1 - len(entry.get("picked", []))


def pickable(entry):
    """Star items still locked, nearest first: what a rank-up can offer."""
    mine, picked = star_count(entry), set(entry.get("picked", []))
    return sorted((i for i in GARAGE if "stars" in i and i["stars"] > mine
                   and i["key"] not in picked), key=lambda i: i["stars"])


def pick_choices(entry):
    """The three locked star items a rank-up offers: the nearest ones, from
    different slots where it can. The same three until one is picked."""
    locked = pickable(entry)
    choice = []
    for i in locked:
        if len(choice) < 3 and i["slot"] not in {c["slot"] for c in choice}:
            choice.append(i)
    choice += [i for i in locked if i not in choice][:3 - len(choice)]
    return [{k: i[k] for k in ("slot", "key", "name", "rarity", "stars")} for i in choice]


def planet_entry(p):
    entry = p.setdefault("planet", {"solved": {}, "code": {}, "runs": {},
                                    "hints": {}, "unlocked": 0,
                                    "uncharted": None, "active": None})
    # Stars, badges and the garage arrived after some saves did.
    for key, value in (("stars", {}), ("badges", []),
                       ("misses", {}), ("errored", {}), ("functions", []), ("now", None),
                       ("found", []), ("routes", {}),
                       ("look", {"paint": "bone", "topper": "none", "trail": "tracks"})):
        entry.setdefault(key, value)
    entry["look"].setdefault("world", "planet")
    entry["look"].setdefault("dance", "spin")
    entry["look"].setdefault("glow", "noglow")
    entry["look"].setdefault("pet", "nopet")
    entry["look"].setdefault("horn", "beep")
    entry["look"].setdefault("wheels", "std")
    entry["look"]["mk"] = mecha_mk(star_count(entry))      # 🤖 Mecha's level, so every screen draws the same one
    entry.setdefault("showoff", None)   # a badge worn on the class screen
    # Two levels went in before The Ledge after some "unlocked" numbers were
    # saved. They count places in SITE_ORDER, so those saves move up by two.
    if "wind_ramp" not in entry:
        entry["wind_ramp"] = True
        if entry["unlocked"] > planet.SITE_ORDER.index("3a") - 2:
            entry["unlocked"] += 2
    # And two more after 1B. (The - 2 above: those two weren't there yet.)
    if "memory_ramp" not in entry:
        entry["memory_ramp"] = True
        if entry["unlocked"] > planet.SITE_ORDER.index("1b"):
            entry["unlocked"] += 2
    return entry


# What students do between runs, which the runs themselves don't show. Only
# counts, by day, for the teacher to see what's being used.
PLANET_EVENTS = {"replay", "step", "scout", "chip", "garage", "levels", "hint", "show_me", "same_code", "idle_help", "together",
                 "shortcut_offered", "shortcut_taken", "shortcut_won"}


def planet_events(p, counts):
    """Add a page's counts ({"replay": 2}) to today's. Anything else is ignored."""
    day = time.strftime("%Y-%m-%d")
    today = planet_entry(p).setdefault("events", {}).setdefault(day, {})
    for kind, n in counts.items():
        if kind in PLANET_EVENTS and isinstance(n, int) and 0 < n <= 1000:
            today[kind] = today.get(kind, 0) + n


def planet_playtime(p, busy):
    """A page says it's still there: time since the last one counts as
    playing if the student pressed something lately. Pages ask every few
    seconds, so a long gap means the laptop was shut, and that isn't play."""
    entry, now = planet_entry(p), time.time()
    gap, entry["pinged"] = now - entry.get("pinged", 0), now
    if busy and gap <= PLAY_GAP:
        today = entry.setdefault("events", {}).setdefault(time.strftime("%Y-%m-%d"), {})
        today["secs"] = today.get("secs", 0) + round(gap)


def planet_minutes(entry):
    """Minutes played today, and how many days they've played at all."""
    days = entry.get("events", {})
    return {"minutes": days.get(time.strftime("%Y-%m-%d"), {}).get("secs", 0) // 60,
            "days": sum(1 for day in days.values() if day.get("secs"))}


def planet_rover_name(p, name):
    """The student's name for their rover: letters, numbers and spaces. It
    shows on their own screen and on their rover's tag in the Rover Lounge,
    where the teacher can wipe it."""
    name = " ".join(re.sub(r"[^\w ]", "", str(name)).split())[:14]
    planet_entry(p)["rover_name"] = name
    return name


def planet_again(p, key):
    """The same code sent again after a miss: the page replays it without
    running it, but a student doing this is stuck, and the teacher should
    see it, so it counts as a miss (not as a new try for Never Give Up)."""
    entry = planet_entry(p)
    entry["misses"][key] = entry["misses"].get(key, 0) + 1
    entry["active"] = int(time.time())
    entry.setdefault("stuck", {}).setdefault(key, entry["active"])
    return {"misses": entry["misses"][key], "can_skip": can_skip(p, key),
            "can_together": can_together(p, key),
            "helpers": planet_helpers(p, key) if entry["misses"][key] >= help_after() else []}


def planet_habits():
    """Today's counts for the whole class, for the teacher's page."""
    day, out = time.strftime("%Y-%m-%d"), {}
    for q in players.values():
        for kind, n in q.get("planet", {}).get("events", {}).get(day, {}).items():
            out[kind] = out.get(kind, 0) + n
    return out


def planet_frontier(p):
    """Index in planet.SITE_ORDER of the furthest site this student may open:
    the first one they haven't solved, counting from the one the teacher (or
    a skip) opened, so clearing it goes on even with skipped sites behind."""
    entry = planet_entry(p)
    last = len(planet.SITE_ORDER) - 1
    if is_ej(p):
        return last
    order, solved = planet.SITE_ORDER, entry["solved"]
    later = max((order.index(k) for k in solved if k in order), default=-1)
    return next((i for i in range(min(entry["unlocked"], last), last + 1)
                 if order[i] not in solved
                 and not (order[i] in planet.LATE_SITES and i < later)), last)


def halloween_on(entry):
    """Is Halloween night out for this student: the event on, and invited?"""
    return bool(planet_class_settings["halloween"] and entry.get("invited"))


def candy_total(entry):
    """The candy in a student's Halloween bag: the best haul on each site."""
    return sum(entry.get("candy", {}).values())


def halloween_frontier(entry):
    """Index in planet.HALLOWEEN_ORDER of the site to play next: the first
    one not done (or skipped). Every Halloween site is open at once, so a
    hard one can wait."""
    order = planet.HALLOWEEN_ORDER
    passed = set(entry["solved"]) | set(entry.get("skipped", []))
    return next((i for i, k in enumerate(order) if k not in passed), len(order) - 1)


def planet_open(p, key):
    if key in planet.HALLOWEEN_ORDER:
        entry = planet_entry(p)
        return halloween_on(entry) or is_ej(p)
    if key in planet.PRACTICE_ORDER:   # all open at once, in easy mode only
        return planet_class_settings["easy"] or is_ej(p)
    if key in planet.BUILD_ORDER:
        return build_open(p, key)
    if key in planet.VOYAGE_ORDER:   # 🚀 Star Voyage: open to everyone, wherever they are
        return True
    if key in planet.SCHOOL_ORDER:
        return school_open(p, planet.find_site(key)[1])
    if key in planet.LESSON_ORDER:
        return lesson_open(p, planet.find_site(key)[1])
    return key in planet.SITE_ORDER and \
        (planet.SITE_ORDER.index(key) <= planet_frontier(p) or key == (planet_class_settings["challenge"] or {}).get("key")) \
        or maker_open(p, key)


def maker_open(p, key):
    return key in planet_levels and planet_class_settings["maker"] and \
        (planet_levels[key]["live"] or planet_levels[key]["by"] == p["id"])


def school_open(p, zone):
    """A school opens with the main route's zone it gets students ready for."""
    first = zone.get("at") or next(z for z in planet.ZONES if z["key"] == zone["before"])["sites"][0]["key"]
    return planet.SITE_ORDER.index(first) <= planet_frontier(p)


IDEA_SITE_WORDS = {"loop": r"\bfor\b", "while": r"\bwhile\b", "if": r"\bif\b",
                   "def": r"\bdef\b", "variable": r"^\s*[a-z_]+\s*=[^=]"}
_idea_sites = {}


def idea_sites(easy):
    """For each coding idea, the first level of this class's route that
    teaches it ({"while": "p39", ...}), so 💭 can say where to learn it next."""
    if easy not in _idea_sites:
        order = (planet.PRACTICE_ORDER if easy else []) + planet.SITE_ORDER
        _idea_sites[easy] = {idea: next((k for k in order if re.search(
            word, planet.find_site(k)[2].get("reference") or "", re.M)), None)
            for idea, word in IDEA_SITE_WORDS.items()}
    return _idea_sites[easy]


def twin_todo(entry, s):
    """A 🗺 twin level this student cleared before it had a twin map, with
    code that doesn't use the level's idea (it counted squares): worth
    coming back to."""
    if not s.get("twin") or s["key"] not in entry["solved"]:
        return False
    return not re.search(r"\b(while|if)\b", entry["code"].get(s["key"], ""))


def lesson_open(p, zone):
    """A lesson opens with the level it leads into."""
    at = planet.lesson_at(zone, planet_class_settings["easy"])
    return bool(at) and planet_open(p, at)


def lesson_next(entry, key):
    """The lesson level to do before level `key`, or None: the first one not
    done (or skipped) of the lessons that lead into it."""
    if key in entry["solved"]:
        return None
    return next((s["key"] for z in planet.lessons_at(key, planet_class_settings["easy"]) for s in z["sites"]
                 if s["key"] not in entry["solved"] and s["key"] not in entry.get("skipped", [])), None)


def lesson_zones(p, entry, zone, first):
    """The lessons for a zone's levels, as the zone list shows them: the ones
    for its first level go before it (`first`), the rest after it, like
    Memory Lane."""
    keys = {s["key"] for s in zone["sites"][:1]} if first else {s["key"] for s in zone["sites"][1:]}
    easy = planet_class_settings["easy"]
    return [{"key": z["key"], "name": z["name"], "blurb": z["blurb"], "zi": z["zi"],
             "school": True, "lesson": True, "at": planet.lesson_at(z, easy),
             "park": planet.lesson_at(z, easy) in planet.PRACTICE_ORDER, "practice": False, "typed": False,
             "hints": z["hints"][:entry["hints"].get(z["key"], 0)], "hint_count": len(z["hints"]),
             "sites": [{"key": s["key"], "name": s["name"], "solved": entry["solved"].get(s["key"]),
                        "stars": shown_stars(s["key"], entry["stars"].get(s["key"], [False] * 3)),
                        "open": lesson_open(p, z), "gift": False}
                       for s in z["sites"]]}
            for z in planet.LESSONS if planet.lesson_at(z, easy) in keys]


def school_next(entry, key):
    """The school site to do before main-route site `key`, or None. Only before
    its zone's first site, so nobody already in the zone is sent back."""
    zone = planet.find_site(key)[1]
    schools = [z for z in planet.SCHOOLS if z.get("at") == key]
    if key == zone["sites"][0]["key"]:
        schools = [z for z in planet.schools_for(zone) if not z.get("at")]
    return next((s["key"] for z in schools for s in z["sites"]
                 if s["key"] not in entry["solved"] and s["key"] not in entry.get("skipped", [])), None)


def build_open(p, key):
    """A Builder's Yard site opens once the student is past the main site
    that teaches its idea (planet.BUILD_AFTER)."""
    return planet.SITE_ORDER.index(planet.BUILD_AFTER[key]) < planet_frontier(p)


def planet_challenge():
    """The level the teacher has set the whole class, and who's done it, in order."""
    now = planet_class_settings["challenge"]
    if not now:
        return None
    return dict(now, name=planet.find_site(now["key"])[2]["name"], tag=now.get("tag", now["key"]))


def planet_variant(p, key):
    zi, zone, s = planet.find_site(key)
    return s["variants"][planet.variant_index(p["id"], s)]


HELP_AFTER = 8    # misses in a row before naming classmates who cleared the site
SKIP_AFTER = 20   # misses in a row before a site can be skipped for now
HALLOWEEN_SKIP_AFTER = 3   # Halloween sites are all open, so skipping one is no big step
EASY_HELP_AFTER, EASY_SKIP_AFTER = 3, 6   # the same, with the teacher's easy mode on


# 🙌 Build it together: the rover builds the site's answer with the student,
# who types it in. After the classmates' names and before Skip, so the way
# out of a site that's too hard is a win and not a hole. The wait is so that
# pressing Transmit over and over isn't a way to get it.
TOGETHER_AFTER, EASY_TOGETHER_AFTER = 10, 5   # misses in a row
TOGETHER_WAIT = 90                            # seconds since the first of them


def help_after():
    return EASY_HELP_AFTER if planet_class_settings["easy"] else HELP_AFTER


def together_after():
    return EASY_TOGETHER_AFTER if planet_class_settings["easy"] else TOGETHER_AFTER


def can_together(p, key):
    """May this student build the site's answer with the rover now? A site
    not done yet (never the finale, never a classmate's level), missed many
    times in a row and for a while."""
    entry = planet_entry(p)
    if not planet_class_settings["together"] or key == planet.UNCHARTED["key"] \
            or key in planet_levels or key in entry["solved"]:
        return False
    if key in entry.get("together", []):   # already begun: it stays open
        return True
    return entry["misses"].get(key, 0) >= together_after() \
        and time.time() - entry.get("stuck", {}).get(key, time.time()) >= TOGETHER_WAIT \
        and planet.answer_for(key, planet.variant_index(p["id"], planet.find_site(key)[2])) is not None


def planet_together(p, key):
    """Start building a site's answer together: the program, the characters
    to type, and what each line does. Kept on the student's entry, so the
    teacher sees it and the win earns the mission star only."""
    if not can_together(p, key):
        return {"error": "Try it your own way a few more times first."}
    entry = planet_entry(p)
    out = planet.together(key, planet.variant_index(p["id"], planet.find_site(key)[2]))
    if key not in entry.setdefault("together", []):
        entry["together"].append(key)
        planet_events(p, {"together": 1})
    # For the teacher's report, which keeps it after they do it their own way:
    # a site many students built is a site that's too hard where it is.
    if key not in entry.setdefault("built", []):
        entry["built"].append(key)
    return out


def built_together(p, key, code):
    """Is this the program the rover and the student built together (and
    not their own since)? Spaces and blank lines don't count."""
    if key not in planet_entry(p).get("together", []):
        return False
    answer = planet.answer_for(key, planet.variant_index(p["id"], planet.find_site(key)[2]))
    tidy = lambda text: [line.rstrip() for line in str(text).split("\n") if line.strip()]
    return bool(answer) and tidy(code) == tidy(answer)


def skip_after():
    return EASY_SKIP_AFTER if planet_class_settings["easy"] else SKIP_AFTER


def planet_helpers(p, key):
    """Up to two classmates in today's lesson (a run in the last hour) who
    cleared this site: someone to ask, most recently active first."""
    since = time.time() - 3600
    # On a 🗺 twin level, only someone who did it with the idea: a classmate
    # who counted squares before it had a twin map would pass on the trick
    # that can't work now.
    found = planet.find_site(key)
    twin = found and found[2].get("twin") and found[2]
    done = [q for q in players.values()
            if q is not p and q.get("planet") and key in q["planet"].get("solved", {})
            and (q["planet"].get("active") or 0) > since
            and not (twin and twin_todo(q["planet"], twin))]
    done.sort(key=lambda q: -q["planet"]["active"])
    return [q["name"] for q in done[:2]]


def closest_yet(p, key, run):
    """A missed run that got further than this student's best miss on a site
    not yet done: words for the toast, like "4 squares from the beacon
    (before: 7)". The first miss only sets the mark."""
    entry = planet_entry(p)
    if run["reached"] or run["error"] or key == planet.UNCHARTED["key"] \
            or key in entry["solved"]:
        return None
    got = planet.progress(planet_variant(p, key), run)
    if not got:
        return None
    way, n, words = got
    best = entry.setdefault("closest", {}).get(key)
    if best is None or (n > best["n"] if way == "more" else n < best["n"]):
        entry["closest"][key] = {"n": n, "words": words}
        return f"{words} (before: {best['words']})" if best else None
    return None


def can_skip(p, key):
    """A long run of misses on the site they're up to (not the finale): the
    next one may open, so nobody stays stuck in one place."""
    entry = planet_entry(p)
    if key in planet.HALLOWEEN_ORDER:
        return key not in entry["solved"] and key != planet.HALLOWEEN_ORDER[-1] \
            and entry["misses"].get(key, 0) >= HALLOWEEN_SKIP_AFTER
    if key in planet.VOYAGE_ORDER + planet.SCHOOL_ORDER + planet.LESSON_ORDER:
        return key not in entry["solved"] and key != planet.VOYAGE_ORDER[-1] \
            and entry["misses"].get(key, 0) >= HALLOWEEN_SKIP_AFTER
    return key in planet.SITE_ORDER and key != planet.UNCHARTED["key"] \
        and key not in entry["solved"] \
        and planet.SITE_ORDER.index(key) == planet_frontier(p) \
        and entry["misses"].get(key, 0) >= skip_after()


def measuring(p, key):
    """Is this site a field measurement (report a number) for this student?"""
    return planet.mission_of(planet_variant(p, key)) == "report"


MECHA_LEVELS = (100, 140)   # the stars Mecha's Mk II and Mk III arrive at


def mecha_mk(stars):
    return 1 + sum(stars >= n for n in MECHA_LEVELS)


def star_count(entry):
    """Stars on the planet. Halloween night's are counted on their own
    (halloween_stars), so the event never moves ranks or the class meter."""
    return sum(sum(v) for k, v in entry["stars"].items() if k not in planet.HALLOWEEN_ORDER)


def halloween_stars(entry):
    return sum(sum(entry["stars"].get(k, [])) for k in planet.HALLOWEEN_ORDER)


def class_stars():
    return sum(star_count(planet_entry(q)) for q in players.values() if q.get("planet"))


def garage_for(entry):
    mine, ours = star_count(entry), class_stars()
    candy, spooky = candy_total(entry), halloween_on(entry)
    garage = []
    for item in GARAGE:
        if "limited" in item:
            open_ = (candy >= item["candy"] if "candy" in item else
                     item["badge"] in entry["badges"] if "badge" in item else
                     item["key"] in entry["found"])
            # Out of the garage once Halloween is over, unless it's theirs.
            if not open_ and not spooky:
                continue
            extra = {"where": f"{planet.find_site(item['find'])[2]['name']} ({item['find'].upper()})"} \
                if "find" in item else \
                {"badge_name": PLANET_BADGES[item["badge"]][1],
                 "badge_how": PLANET_BADGES[item["badge"]][2]} if "badge" in item else {}
            garage.append(dict(item, open=open_, **extra))
        elif "stars" in item:
            garage.append(dict(item, open=mine >= item["stars"]
                               or item["key"] in entry.get("picked", [])))
        elif "trophies" in item:
            garage.append(dict(item, open=entry.get("trophies", 0) >= item["trophies"]))
        elif "badge" in item:
            garage.append(dict(item, open=item["badge"] in entry["badges"],
                               badge_name=PLANET_BADGES[item["badge"]][1],
                               badge_how=PLANET_BADGES[item["badge"]][2]))
        elif "class" in item:
            garage.append(dict(item, open=ours >= item["class"]))
        elif "shop" in item:
            garage.append(dict(item, open=bool(entry["look"].get("art"))))
        else:
            found = item["key"] in entry["found"]
            # A practice zone's gift only shows while there are practice zones.
            if item["find"] in planet.PRACTICE_ORDER and not found \
                    and not planet_class_settings["easy"]:
                continue
            s = planet.find_site(item["find"])[2]
            garage.append(dict(item, open=found, where=f"{s['name']} ({s['key'].upper()})"))
    return garage


def gift_for(p, key):
    """Where this student's mystery gift is on a site, while it's still there."""
    item = GIFTS.get(key)
    if item is None or item["key"] in planet_entry(p)["found"]:
        return None
    s = planet.find_site(key)[2]
    return list(planet.gift_square(key, planet.variant_index(p["id"], s)))


def class_record(key):
    """The fewest ticks anyone has completed this site's mission in, and who."""
    best = None
    for q in players.values():
        entry = q.get("planet") or {}
        ticks = entry.get("solved", {}).get(key)
        # (A site built together with the rover isn't a time to beat.)
        if ticks is not None and key not in entry.get("together", ()) \
                and (best is None or ticks < best["ticks"]):
            best = {"ticks": ticks, "name": q["name"]}
    return best


def code_in(data):
    """The program a request sent: text, or nothing (never the word "None")."""
    code = data.get("code", "")
    return code if isinstance(code, str) else ""


GHOST_MAX = 400   # frames kept of a record route
TRIES_KEPT = 6       # recent tries kept per site
TRY_CODE_MAX = 1500  # characters of code kept for each


def ghostly(key, s):
    """Can this site have a record ghost? Only where everyone has the same map."""
    return key != planet.UNCHARTED["key"] and not s.get("per_student") \
        and key not in planet.NIGHTLY


def class_ghost(key):
    """The class record's route on a site, to race in the replay: the fewest
    ticks among students whose best route was kept."""
    best = None
    for q in players.values():
        entry = q.get("planet") or {}
        ticks, route = entry.get("solved", {}).get(key), entry.get("routes", {}).get(key)
        if route and ticks is not None and (best is None or ticks < best["ticks"]):
            best = {"name": q["name"], "ticks": ticks, "route": route}
    return best


def ghost_for(p, key):
    """The record ghost a student sees: once they've completed the site."""
    zi, zone, s = planet.find_site(key)
    if not ghostly(key, s) or key not in planet_entry(p)["solved"] or measuring(p, key):
        return None
    return class_ghost(key)


def feed(text):
    planet_feed.append({"at": int(time.time()), "text": text})
    del planet_feed[:-40]


def shown_stars(key, stars):
    """A site's stars as the student sees them: one on a practice site."""
    return stars[:planet.stars_max(planet.find_site(key)[2])]


# ---- Levels the class makes. Nothing here earns stars: a level is for playing,
# and its maker's reward is classmates beating it. A new level stays private
# until its maker has beaten it with code, so every level can be done.
MAKER_MAX = 4       # levels one student keeps
MAKER_FANS = 3      # classmates beating a level, for its maker's badge
MAKER_TESTS = 3     # classmates' levels beaten, for the Level Tester badge
MAKER_NAME_MAX = 24


def maker_save(p, data):
    """Save a drawing as a new level, or over one of this student's. Changing
    a level takes it down until it's been beaten again."""
    rows = data.get("rows")
    playable, why = planet.class_map(rows)
    if playable is None:
        return {"error": why}
    samples, beacon = planet.class_cut_off(rows)
    if samples or beacon:
        cut = " and ".join(filter(None, [samples and (f"{samples} 🧪 samples" if samples > 1 else "a 🧪 sample"),
                                         beacon and "the 🛰 beacon"]))
        return {"error": f"Your rover can't reach {cut} from the 🚙 start: rock or craters are in the way, "
                         f"and nobody could beat it. Open a path, then press Test drive again."}
    raw = clean_player_name(data.get("name", ""))
    # Keep emoji (a rocket is a level name to a 9-year-old) but never let a
    # name carry markup of its own.
    name = " ".join(re.sub(r'[\x00-\x1f\x7f<>"&]', "", raw).split())[:MAKER_NAME_MAX]
    if not name:
        return {"error": "Give your level a name."}
    key = str(data.get("key"))
    level = planet_levels.get(key)
    if level and level["by"] != p["id"]:
        return {"error": "That level is someone else's."}
    if not level:
        if sum(x["by"] == p["id"] for x in planet_levels.values()) >= MAKER_MAX:
            return {"error": f"{MAKER_MAX} levels each. Delete one to make another."}
        key = f"m{planet_class_settings['maker_next']}"
        planet_class_settings["maker_next"] += 1
        level = planet_levels[key] = {"key": key, "by": p["id"], "by_name": p["name"],
                                      "plays": 0, "wins": 0, "best": None}
    level.update(name=name, rows=rows, live=False)
    planet.add_class_level(key, name, p["name"], rows)
    return {"key": key}


def maker_delete(key):
    planet_levels.pop(key, None)
    planet.drop_class_level(key)


def maker_record(p, key, code, results):
    """A run on a class level: published if it's its maker's first win, and
    counted for the maker if not."""
    entry = planet_entry(p)
    level, run = planet_levels[key], results[0]
    entry["active"] = int(time.time())
    # Like any other level, keep the program on the server so a student on
    # another laptop gets their code back. Class levels earn no stars.
    entry["code"][key] = code
    entry["runs"][key] = entry["runs"].get(key, 0) + 1
    mine = level["by"] == p["id"]
    wins = entry.setdefault("level_wins", {})
    earned, published = [], False

    def badge(who, name):
        if name not in who["badges"]:
            who["badges"].append(name)
            icon, title, how = PLANET_BADGES[name]
            if who is entry:
                earned.append({"icon": icon, "name": title, "how": how})
            feed(f"{icon} {players[level['by']]['name'] if name == 'fans' else p['name']} earned {title}")

    if not mine:
        level["plays"] += 1
    if run["reached"]:
        first = key not in wins
        wins[key] = min(run["ticks"], wins.get(key, run["ticks"]))
        if not level["best"] or run["ticks"] < level["best"]["ticks"]:
            level["best"] = {"ticks": run["ticks"], "name": p["name"]}
        if mine and not level["live"]:
            level["live"] = published = True
            feed(f"🛠 {p['name']} made a level: {level['name']}")
            badge(entry, "maker")
        elif first and not mine:
            level["wins"] += 1
            # Who beat it, newest last, for the maker's screen to say so.
            level["fans"] = (level.get("fans", []) + [p["name"]])[-20:]
            feed(f"🛠 {p['name']} beat {level['by_name']}'s level {level['name']}")
            if level["wins"] >= MAKER_FANS and level["by"] in players:
                badge(planet_entry(players[level["by"]]), "fans")
            if sum(1 for k in wins if k in planet_levels and planet_levels[k]["by"] != p["id"]) >= MAKER_TESTS:
                badge(entry, "tester")
    return {"stars": [run["reached"]], "best": [key in wins], "new_stars": 0, "total_stars": star_count(entry),
            "record": None, "badges": earned, "unlocked": [], "found": [], "first_try": False, "rank_up": None,
            "zone_cleared": None, "missions_done": [], "trophy": False, "can_skip": False, "closer": None,
            "misses": 0, "helpers": [], "candy": None, "published": published}


def maker_news(p):
    """Changes when the Class Workshop has something new for this student: a
    level went live (or was taken down), or one of theirs was beaten."""
    if not planet_class_settings["maker"]:
        return ""
    live = sorted(k for k, x in planet_levels.items() if x["live"])
    return f"{','.join(live)}:{sum(x['wins'] for x in planet_levels.values() if x['by'] == p['id'])}"


def maker_zone(p):
    """The Class Workshop on the student's Levels screen."""
    wins = planet_entry(p).get("level_wins", {})
    sites = [{"key": k, "name": x["name"], "by": x["by_name"], "beaten": x["wins"],
              "mine": x["by"] == p["id"], "live": x["live"], "open": True, "gift": False,
              "fans": x.get("fans", [])[-3:] if x["by"] == p["id"] else None,
              "solved": wins.get(k), "stars": [k in wins], "rows": x["rows"] if x["by"] == p["id"] else None}
             for k, x in planet_levels.items() if x["live"] or x["by"] == p["id"]]
    return {"key": planet.WORKSHOP["key"], "name": planet.WORKSHOP["name"], "blurb": planet.WORKSHOP["blurb"],
            "zi": planet.WORKSHOP["zi"], "workshop": True, "hints": [], "hint_count": 0, "sites": sites}


def planet_state(p):
    """The student's map of the planet: every zone and site, with stars,
    what's open, hints, saved functions, badges and the garage."""
    entry = planet_entry(p)
    frontier = planet_frontier(p)
    current = planet.SITE_ORDER[frontier]
    current = school_next(entry, current) or current
    zones = []
    if planet_class_settings["easy"] or is_ej(p):
        # The practice zones come first, every site open: a younger class starts there.
        for zone in planet.PRACTICE_ZONES:
            zones += lesson_zones(p, entry, zone, True)
            zones.append({
                "key": zone["key"], "name": zone["name"], "blurb": zone["blurb"],
                "zi": zone.get("zi", 0), "practice": True, "typed": zone.get("typed", False),
                "hints": zone["hints"][:entry["hints"].get(zone["key"], 0)],
                "hint_count": len(zone["hints"]),
                "sites": [{"key": s["key"], "name": s["name"],
                           "solved": entry["solved"].get(s["key"]),
                           "stars": shown_stars(s["key"], entry["stars"].get(s["key"], [False] * 3)),
                           "open": True, "gift": gift_for(p, s["key"]) is not None,
                           "twin_todo": twin_todo(entry, s)}
                          for s in zone["sites"]]})
            zones += lesson_zones(p, entry, zone, False)
        moved_on = any(k in entry["solved"] for k in planet.SITE_ORDER)
        current = next((k for k in planet.PRACTICE_ORDER if k not in entry["solved"]
                        and not (moved_on and k in planet.LATE_PRACTICE)), current)
    current = lesson_next(entry, current) or current
    for zi, zone in enumerate(planet.ZONES):
        for school in planet.schools_for(zone):
            zones += lesson_zones(p, entry, school, True)
            zones.append({
                "key": school["key"], "name": school["name"], "blurb": school["blurb"],
                "zi": school["zi"], "school": True, "at": school.get("at"), "practice": school.get("kids", False),
                "typed": school.get("typed", False),
                "hints": school["hints"][:entry["hints"].get(school["key"], 0)],
                "hint_count": len(school["hints"]),
                "sites": [{"key": s["key"], "name": s["name"],
                           "solved": entry["solved"].get(s["key"]),
                           "stars": shown_stars(s["key"], entry["stars"].get(s["key"], [False] * 3)),
                           "open": school_open(p, school), "gift": False}
                          for s in school["sites"]]})
        zones += lesson_zones(p, entry, zone, True)
        zones.append({
            "key": zone["key"], "name": zone["name"], "blurb": zone["blurb"], "zi": zi,
            "hints": zone["hints"][:entry["hints"].get(zone["key"], 0)],
            "hint_count": len(zone["hints"]),
            "sites": [{"key": s["key"], "name": s["name"],
                       "solved": entry["solved"].get(s["key"]),
                       "stars": entry["stars"].get(s["key"], [False] * 3),
                       "open": planet.SITE_ORDER.index(s["key"]) <= frontier
                       or s["key"] == (planet_class_settings["challenge"] or {}).get("key"),
                       "gift": gift_for(p, s["key"]) is not None}
                      for s in zone["sites"]]})
        zones += lesson_zones(p, entry, zone, False)
    # Builder's Yard: bigger programs, each open once its idea has been taught.
    for zone in planet.BUILD_ZONES:
        zones.append({
            "key": zone["key"], "name": zone["name"], "blurb": zone["blurb"],
            "zi": zone.get("zi", 0), "build": True,
            "hints": zone["hints"][:entry["hints"].get(zone["key"], 0)],
            "hint_count": len(zone["hints"]),
            "sites": [{"key": s["key"], "name": s["name"],
                       "solved": entry["solved"].get(s["key"]),
                       "stars": entry["stars"].get(s["key"], [False] * 3),
                       "open": build_open(p, s["key"]),
                       "after": planet.BUILD_AFTER[s["key"]].upper(),
                       "gift": False}
                      for s in zone["sites"]]})
    spooky = halloween_on(entry) or is_ej(p)
    if spooky:
        for zone in planet.HALLOWEEN_ZONES:
            zones.append({
                "key": zone["key"], "name": zone["name"], "blurb": zone["blurb"],
                "zi": zone.get("zi", 0), "halloween": True,
                "hints": zone["hints"][:entry["hints"].get(zone["key"], 0)],
                "hint_count": len(zone["hints"]),
                "sites": [{"key": s["key"], "name": s["name"],
                           "solved": entry["solved"].get(s["key"]),
                           "stars": entry["stars"].get(s["key"], [False] * 3),
                           "open": True,
                           "gift": gift_for(p, s["key"]) is not None}
                          for s in zone["sites"]]})
    # 🚀 Star Voyage: every site open, for everyone. Kids zones drive by hand first.
    for zone in planet.VOYAGE_ZONES:
        zones.append({
            "key": zone["key"], "name": zone["name"], "blurb": zone["blurb"],
            "zi": zone.get("zi", 0), "voyage": True, "practice": zone.get("kids", False),
            "typed": not zone.get("kids", False),
            "hints": zone["hints"][:entry["hints"].get(zone["key"], 0)],
            "hint_count": len(zone["hints"]),
            "sites": [{"key": s["key"], "name": s["name"],
                       "solved": entry["solved"].get(s["key"]),
                       "stars": entry["stars"].get(s["key"], [False] * planet.stars_max(s))[:planet.stars_max(s)],
                       "open": True, "gift": gift_for(p, s["key"]) is not None}
                      for s in zone["sites"]]})
    workshop = maker_zone(p)
    if planet_class_settings["maker"] and workshop["sites"]:
        zones.append(workshop)
    # Rewards to pick, while there's something left to pick.
    choices = pick_choices(entry) if picks_left(entry) > 0 else []
    return {"you": {"name": p["name"], "ran": any(entry["runs"].values())}, "zones": zones,
            "current": current, "last_site": entry["now"] and entry["now"]["site"],
            "yours": planet.type_yourself(planet.find_site(current)[0]),
            "uncharted": entry["uncharted"],
            "total_stars": star_count(entry),
            "max_stars": 3 * len(planet.SITE_ORDER + planet.BUILD_ORDER)
            + sum(planet.stars_max(planet.find_site(k)[2]) for k in planet.VOYAGE_ORDER + planet.SCHOOL_ORDER + planet.LESSON_ORDER)
            + (sum(planet.stars_max(planet.find_site(k)[2]) for k in planet.PRACTICE_ORDER)
               if planet_class_settings["easy"] else 0),
            "rank": rank_for(star_count(entry)),
            "picks": min(picks_left(entry), len(pickable(entry))) if choices else 0,
            "sound": planet_class_settings["sound"], "maker": planet_class_settings["maker"],
            "rover_name": entry.get("rover_name", ""),
            "challenge": planet_challenge(),
            "pick_choices": choices,
            "missions": missions_view(entry),
            "idea_sites": idea_sites(planet_class_settings["easy"]),
            "badges": [{"key": k, "icon": b[0], "name": b[1], "how": b[2],
                        "earned": k in entry["badges"], "limited": k in HALLOWEEN_BADGES}
                       for k, b in PLANET_BADGES.items()
                       if k not in HALLOWEEN_BADGES or spooky or k in entry["badges"]],
            "halloween": halloween_view(entry) if spooky else None,
            "look": entry["look"], "garage": garage_for(entry), "showoff": entry["showoff"],
            "functions": entry["functions"], "paint_code": entry.get("paint_code"),
            "presets": entry.get("presets") or [None] * PRESETS,
            "lounge": planet_lounge["open"], "team": team_room["open"], "show_code": entry.get("show_code"),
            "farm": planet_class_settings["farm"], "levels_news": maker_news(p),
            "has_show": bool(entry.get("show")),
            "class": {"stars": class_stars(), "goals": CLASS_GOALS}}


def halloween_view(entry):
    """Halloween night as the student sees it: the candy in the bag, the
    candy road, and the stars and sites done."""
    candy = candy_total(entry)
    return {"candy": candy, "stars": halloween_stars(entry),
            "max_stars": 3 * len(planet.HALLOWEEN_ORDER),
            "done": sum(k in entry["solved"] for k in planet.HALLOWEEN_ORDER),
            "sites": len(planet.HALLOWEEN_ORDER),
            "first": planet.HALLOWEEN_ORDER[0],
            "next": planet.HALLOWEEN_ORDER[halloween_frontier(entry)],
            "road": [{"slot": i["slot"], "key": i["key"], "name": i["name"],
                      "candy": i["candy"], "rarity": i["rarity"], "open": candy >= i["candy"]}
                     for i in CANDY_ROAD]}


def planet_site(p, key):
    """One site as the student sees it before running: the map, its three
    goals and crystals, but none of the hidden rules (wind, sunlight timing,
    portal wiring)."""
    zi, zone, s = planet.find_site(key)
    entry = planet_entry(p)
    view = {"key": key, "name": s["name"], "brief": s["brief"],
            "zone": zone["name"], "sensors": zone.get("sensors") or planet.sensors_for(zi),
            "code": entry["code"].get(key, ""),
            "solved": entry["solved"].get(key),
            "stars": shown_stars(key, entry["stars"].get(key, [False] * 3)),
            "misses": entry["misses"].get(key, 0), "can_skip": can_skip(p, key),
            "can_together": can_together(p, key),
            "record": None if key == planet.UNCHARTED["key"] or measuring(p, key)
            else class_record(key)}
    if key == planet.UNCHARTED["key"]:
        view["goals"] = ["🪐 Reach 1 planet", "🪐 Reach 3 planets in one run",
                         "🪐 Reach all 5 in one run"]
        sample = planet.UNCHARTED_SAMPLE
        view.update(map=sample["map"], dir=1, mission="beacon",
                    battery=sample["battery"], crystals=[])
    else:
        v = planet_variant(p, key)
        view.update(map=v["map"], dir=v.get("dir", 1), mission=planet.mission_of(v),
                    # The gauge shows from the start: what drains it is the hidden part.
                    battery=v.get("battery", planet.BATTERY_MAX)
                    if "battery" in zone["rules"] else None,
                    crystals=v.get("crystals", []), goals=planet.goals(s, v), memory=v.get("memory"),
                    tips=planet.star_tips(s, v), coach=s["coach"], gusts=v["wind"] if v.get("forecast") else None,
                    gift=gift_for(p, key), drills=v.get("drills"),
                    # A zone that brings something new says what it is on its first site.
                    new=zone.get("new") if zone["sites"][0] is s else None,
                    ghost=ghost_for(p, key), ghosts=v.get("ghosts"), paint=v.get("paint"),
                    halloween=key in planet.HALLOWEEN_ORDER, typed=s.get("typed", False),
                    start_code=s.get("start"), watch=s.get("watch"))
        if s.get("twin"):
            twin = planet.twin_variant(s, planet.variant_index(p["id"], s))
            view["twin"] = {"map": twin["map"], "dir": twin.get("dir", 1)}
            view["loops"] = planet.twin_loops(s)
            view["check"] = planet.twin_check(s)
    view["warmup"] = planet_class_settings["warmup"]
    if key in planet_levels:
        wins = entry.get("level_wins", {})
        view.update(stars=[key in wins], solved=wins.get(key), record=planet_levels[key]["best"])
    return view


def code_features(code):
    """Which Python a program uses, for the coding badges."""
    try:
        nodes = list(ast.walk(ast.parse(code)))
    except SyntaxError:
        return set()
    found = set()
    for n in nodes:
        if isinstance(n, ast.For):
            found.add("loop")
        elif isinstance(n, ast.While):
            found.add("while")
        elif isinstance(n, ast.If):
            found.add("if")
        elif isinstance(n, ast.FunctionDef):
            found.add("def")
        elif isinstance(n, ast.Call) and getattr(n.func, "id", None) == "print":
            found.add("print")
    if planet.uses_variable(code):
        found.add("variable")
    return found


def challenge_badges(code, results):
    """Which code challenges a run that got there met (see CHALLENGE_BADGES)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    found = set()
    loops = (ast.For, ast.While)
    own = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    is_own_call = lambda n: isinstance(n, ast.Call) and getattr(n.func, "id", None) in own
    calls = sum(is_own_call(n) for n in ast.walk(tree))
    for n in ast.walk(tree):
        if isinstance(n, loops):
            inside = [m for m in ast.walk(n) if m is not n]
            if any(isinstance(m, loops) for m in inside):
                found.add("nested")
            # A call in a loop runs again and again: it counts as three.
            calls += 2 * sum(is_own_call(m) for m in inside)
        elif isinstance(n, ast.Call) and getattr(n.func, "id", None) == "print":
            said = " ".join(str(a.value).lower() for a in n.args   # numbers too: print(6, 7)
                            if isinstance(a, ast.Constant) and isinstance(a.value, (str, int)))
            found.update(b for word, b in PRINT_CHALLENGES.items() if word in said)
    if calls >= 3 and any(r.get("own_function") for r in results):
        found.add("fan")
    if max(sum(f.get("e") == "jump" for f in r["frames"]) for r in results) >= 10:
        found.add("kangaroo")
    return found


def challenge_place(p, key, reached):
    """A win on the class challenge: where this student came, the first time."""
    now = planet_class_settings["challenge"]
    if not reached or not now or now["key"] != key or p["name"] in now["done"]:
        return None
    now["done"].append(p["name"])
    feed(f"🎯 {p['name']} is number {len(now['done'])} to finish the class challenge")
    return len(now["done"])


def race_keep(p, key, code, result, run):
    """A win on the class challenge goes in the race, if it's this student's
    quickest. It's the route the rover really drove, so it has to get there."""
    if key != (planet_class_settings["challenge"] or {}).get("key") or not result["reached"]:
        return False
    if key != planet_race["key"]:      # a challenge from before the server restarted
        planet_race.update(key=key, runs={})
    old = planet_race["runs"].get(p["id"])
    if not old or result["ticks"] < old["ticks"]:
        planet_race["runs"][p["id"]] = {"name": p["name"], "site": key, "look": run["look"], "map": run["map"],
                                        "path": run["path"], "marks": run["marks"], "zone_key": run["zone_key"],
                                        "crystals": run["crystals"], "paint": run["paint"], "gift": run["gift"],
                                        "sun_width": run["sun_width"],
                                        "ghosts": run["ghosts"], "end": run["end"], "reached": True,
                                        "ticks": result["ticks"], "chars": count_chars(code, "python"),
                                        "code": "\n".join(line for line in code.strip().splitlines()
                                                          if not line.strip().startswith("#"))}
    return True


def race_lineup():
    """Everyone in the race, for the class screen."""
    key = planet_race["key"]
    return {"key": key, "name": planet.find_site(key)[2]["name"] if key else None,
            "racers": sorted(planet_race["runs"].values(), key=lambda run: run["name"])}


def planet_record(p, key, code, results):
    """Save a run and work out everything it earned: stars, badges, a class
    record, garage unlocks."""
    if key in planet_levels:
        return maker_record(p, key, code, results)
    entry = planet_entry(p)
    zi, zone, s = planet.find_site(key)
    entry["code"][key] = code
    entry["runs"][key] = entry["runs"].get(key, 0) + 1
    entry["active"] = int(time.time())
    last = results[0]["frames"][-1]
    # What went wrong, in the student's own banner words, for the teacher's view.
    first = results[0]
    said = None if first["reached"] else first["error"] or (first["explain"] or {}).get("what")
    entry["now"] = {"site": key, "code": code, "pos": [last["r"], last["c"]],
                    "end": first["end"], "map": first.get("map"),
                    "said": said and short_said(said)}
    # The last few tries on each site, so it shows where a student got
    # stuck and not only where they ended up.
    tries = entry.setdefault("tries", {}).setdefault(key, [])
    tries.append({"at": entry["active"], "code": code[:TRY_CODE_MAX], "end": first["end"],
                  "said": said and short_said(said)})
    del tries[:-TRIES_KEPT]
    before_open = {i["key"] for i in garage_for(entry) if i["open"]}
    before_stars = star_count(entry)
    before_spooky = halloween_stars(entry)
    before_class = class_stars()
    zone_done = lambda: all(x["key"] in entry["solved"] for x in zone["sites"])
    zone_before = zone_done()
    # Never completed before, and this is the first transmit here.
    first_try = entry["runs"][key] == 1 and key not in entry["solved"]
    new_level = key not in entry["solved"]
    # A mystery gift opens when the rover drives over it, mission or not.
    found = []
    gift = gift_for(p, key)
    mine = next((r for r in results if r.get("which") == "yours"), results[0])
    opened = next((f for f in mine["frames"] if [f["r"], f["c"]] == gift), None)
    if gift and opened:
        item = GIFTS[key]
        entry["found"].append(item["key"])
        mine["log"].append(f"tick {opened['t']}: 🎁 found a mystery gift: {item['name']}!")
        found.append({"slot": item["slot"], "key": item["key"], "name": item["name"],
                      "rarity": item["rarity"]})
        feed(f"🎁 {p['name']} found a mystery gift on {s['name']}: {item['name']}")
    earned = []
    record = None
    fixed = False
    helped = built_together(p, key, code)
    own_way = False   # a site built with the rover, now done with their own code

    def badge(key_):
        if key_ not in entry["badges"]:
            entry["badges"].append(key_)
            icon, name, how = PLANET_BADGES[key_]
            earned.append({"icon": icon, "name": name, "how": how})
            # A first win with an idea says the idea, for the class to hear.
            feed(f"{icon} {p['name']} won with {IDEA_WORDS[key_]} for the first time!"
                 if key_ in IDEA_WORDS else f"{icon} {p['name']} earned {name}")

    if key == planet.UNCHARTED["key"]:
        reached = sum(r["reached"] for r in results)
        score = {"reached": reached,
                 "ticks": sum(r["ticks"] for r in results if r["reached"])}
        best = entry["uncharted"]
        if best is None or (score["reached"], -score["ticks"]) > \
                (best["reached"], -best["ticks"]):
            entry["uncharted"] = score
        if reached:
            entry["solved"].setdefault(key, score["ticks"])
        run_stars = [reached >= 1, reached >= 3, reached == len(results)]
        if reached == len(results):
            badge("hopper")
        reached_any = reached > 0
    else:
        run = results[0]
        v = planet_variant(p, key)
        run_stars = planet.stars(s, v, run, code)
        reached_any = run["reached"]
        if helped and run["reached"]:
            # Built with the rover: the mission star, no record and no ghost.
            run_stars = [True, False, False]
            entry["solved"].setdefault(key, run["ticks"])
        elif run["reached"]:
            previous = class_record(key)
            best = entry["solved"].get(key)
            if key in entry.get("together", []):
                # Their own code now: this is the time that counts.
                entry["together"].remove(key)
                best = None
                own_way = True
            entry["solved"][key] = run["ticks"] if best is None else min(best, run["ticks"])
            # The route of a new best, for the record ghost others race.
            if ghostly(key, s) and not measuring(p, key) and (best is None or run["ticks"] < best):
                entry["routes"][key] = [[f["r"], f["c"]] for f in run["frames"]][:GHOST_MAX]
            # A measurement takes a tick or two, so it has no records to beat.
            if measuring(p, key):
                previous = {"ticks": 0}
            if previous is None:
                record = {"ticks": run["ticks"], "name": p["name"], "first": True}
                feed(f"🚩 {p['name']} was first to complete {s['name']}")
            elif run["ticks"] < previous["ticks"]:
                record = {"ticks": run["ticks"], "name": p["name"], "first": False}
                feed(f"🏆 {p['name']} set a class record on {s['name']}: "
                     f"{run['ticks']} ticks")
                badge("record")
    stars = [a or b for a, b in zip(entry["stars"].get(key, [False] * 3), run_stars)]
    entry["stars"][key] = stars
    new_stars = star_count(entry) - before_stars

    # Coding badges, for runs that got there.
    if reached_any:
        badge("first")
        # (The coding badges are for code that's the student's own.)
        for feature in () if helped else sorted(code_features(code)):
            # Architect wants a def that ran, not one that only sits there.
            if feature != "def" or any(r.get("own_function") for r in results):
                badge(feature)
        for challenge in () if helped else sorted(challenge_badges(code, results)):
            badge(challenge)
        if entry["errored"].get(key):
            badge("fixer")
            fixed = True
        if entry.get("changed", {}).get(key, 0) >= 5:
            badge("grit")
        if first_try:
            entry["first_tries"] = entry.get("first_tries", 0) + 1
            if entry["first_tries"] >= 5:
                badge("sharp")
        entry["misses"][key] = 0
        entry.setdefault("changed", {})[key] = 0
        entry.get("stuck", {}).pop(key, None)
    else:
        entry["misses"][key] = entry["misses"].get(key, 0) + 1
        entry.setdefault("stuck", {}).setdefault(key, entry["active"])
        # Never Give Up is for trying something else, not sending it again.
        if len(tries) < 2 or tries[-2]["code"] != tries[-1]["code"]:
            changed = entry.setdefault("changed", {})
            changed[key] = changed.get(key, 0) + 1
    entry["errored"][key] = any(r.get("error") for r in results)
    # (Closer on the twin map isn't closer on theirs: its "closest" is their own map's.)
    closer = closest_yet(p, key, results[0]) if results[0] is mine else None
    if all(run_stars):
        badge("triple")
        if key != planet.UNCHARTED["key"]:
            feed(f"🌟 {p['name']} earned all three stars on {s['name']}")
    if sum(v[2] for k, v in entry["stars"].items() if k != planet.UNCHARTED["key"]) >= 5:
        badge("compact")
    crystal_sites = [k for k, c in planet.CHALLENGES.items() if c["bonus"]["kind"] == "crystals"]
    if all(entry["stars"].get(k, [0, 0, 0])[1] for k in crystal_sites):
        badge("crystals")
    if all(GIFTS[k]["key"] in entry["found"] for k in MAIN_GIFTS):
        badge("hunter")
    candy = None
    if key in planet.HALLOWEEN_ORDER:
        candy = halloween_rewards(p, entry, key, code, results[0], badge)
    for z in planet.ZONES[:-1]:
        if all(all(entry["stars"].get(x["key"], [False])) for x in z["sites"]):
            badge("master_" + z["key"])
    if all(x["key"] in entry["solved"] for x in planet.PAINT_PLANET["sites"]):
        badge("v_painter")
    if all(x["key"] in entry["solved"] for x in planet.PICTURE_ZOO["sites"]):
        badge("v_zoo")
    if all(all(entry["stars"].get(x["key"], [False])) for x in planet.PATTERN_STUDIO["sites"]):
        badge("v_studio")
    if all(all(entry["stars"].get(x["key"], [False])) for x in planet.MYSTERY_MURALS["sites"]):
        badge("v_murals")

    unlocked = [i for i in garage_for(entry)
                if i["open"] and i["key"] not in before_open and "find" not in i]
    # A class goal this run reached: the projector's feed says so for everyone.
    for item in GARAGE:
        if "class" in item and before_class < item["class"] <= class_stars():
            feed(f"🎉 The class reached {item['class']} ★ together: everyone "
                 f"unlocked {item['name']}!")
    rank = rank_for(star_count(entry))
    rank_up = rank if rank["name"] != rank_for(before_stars)["name"] else None
    # The last site of a zone: a moment of its own, and a look at what's next.
    cleared = None
    if not zone_before and zone_done():
        if zone in planet.HALLOWEEN_ZONES:
            # They're all open, so the next is the first with a site still to do.
            nxt = next((z for z in planet.HALLOWEEN_ZONES
                        if any(t["key"] not in entry["solved"] for t in z["sites"])), None)
        elif zone in planet.BUILD_ZONES:
            nxt = None
        elif zone in planet.VOYAGE_ZONES:
            later = planet.VOYAGE_ZONES[planet.VOYAGE_ZONES.index(zone) + 1:]
            nxt = later[0] if later else None
        elif zone in planet.PRACTICE_ZONES:
            nxt = (planet.PRACTICE_ZONES + planet.ZONES[:1])[planet.PRACTICE_ZONES.index(zone) + 1]
        else:
            nxt = planet.zone_after(zone, planet_class_settings["easy"])
        cleared = {"name": zone["name"], "key": zone["key"],
                   "next": nxt and {"name": nxt["name"], "key": nxt["key"],
                                    "blurb": nxt.get("blurb", "")}}
        feed(f"🗺 {p['name']} cleared {zone['name']}")
    # Today's missions this run moved on.
    keys, today = missions_today(entry)
    before_missions = {k for k in keys if today["progress"].get(k, 0) >= MISSIONS[k][2]}
    # Halloween stars stay out of ranks, but they count for today's missions.
    gains = {"stars": new_stars + halloween_stars(entry) - before_spooky,
             "first": int(bool(first_try and reached_any)),
             "triple": int(all(run_stars))}
    if reached_any:
        if key not in today["sites"]:
            today["sites"].append(key)
        gains["sites"] = 1 if len(today["sites"]) > today["progress"].get("sites", 0) else 0
        for feature in () if helped else code_features(code):
            if feature != "def" or any(r.get("own_function") for r in results):
                gains[feature] = 1
        if fixed:
            gains["fixer"] = 1
    for k in keys:
        if gains.get(k):
            today["progress"][k] = today["progress"].get(k, 0) + gains[k]
    done_now = [k for k in keys if today["progress"].get(k, 0) >= MISSIONS[k][2]
                and k not in before_missions]
    trophy = bool(done_now) and len(before_missions) + len(done_now) == len(keys)
    if trophy:
        entry["trophies"] = entry.get("trophies", 0) + 1
        badge("daily")
        feed(f"🏆 {p['name']} finished all of today's missions")
    if done_now:
        unlocked = [i for i in garage_for(entry)
                    if i["open"] and i["key"] not in before_open and "find" not in i]
    # Something epic or legendary: the class hears about it.
    for i in unlocked:
        if i["rarity"] in ("epic", "legendary") and "class" not in i:
            feed(f"✨ {p['name']} unlocked {i['name']}, a {i['rarity']} {i['slot']}!")
    planet_runs.append({
        "n": (planet_runs[-1]["n"] + 1) if planet_runs else 1, "at": entry["active"],
        "id": p["id"], "name": p["name"], "site": key, "site_name": s["name"],
        "zone": zone["name"], "zone_key": zone["key"],
        "map": first.get("map") or planet_variant(p, key)["map"],
        "path": [[f["r"], f["c"], f.get("e")] + ([f["kn"][:2]] if f.get("kn") else [])
                 for f in first["frames"]][:RUN_PATH_MAX],
        # What the class screens need to draw the run as the student saw it:
        # which way the rover faced, samples picked, rock drilled, boulders
        # pushed, cracks, flags and keys, frame by frame, and what lay on the map.
        "marks": [{k: f[k] for k in RUN_MARKS if k in f} for f in first["frames"]][:RUN_PATH_MAX],
        "crystals": [] if key == planet.UNCHARTED["key"] else planet_variant(p, key).get("crystals", []),
        "paint": None if key == planet.UNCHARTED["key"] else planet_variant(p, key).get("paint"),
        "gift": gift, "sun_width": first.get("sun_width", 0),
        "ghosts": planet.find_site(key)[2]["variants"][planet.variant_index(p["id"], s)].get("ghosts")
        if key != planet.UNCHARTED["key"] else None,
        "end": first["end"], "reached": bool(reached_any), "code": code[:TRY_CODE_MAX],
        "stars": shown_stars(key, run_stars), "best": shown_stars(key, stars),
        "new_stars": new_stars, "said": said and short_said(said),
        "record": bool(record), "first_try": bool(first_try and reached_any),
        "cleared": cleared and cleared["name"], "look": dict(entry["look"])})
    del planet_runs[:-RUNS_KEPT]
    in_race = race_keep(p, key, code, first, planet_runs[-1])
    today = entry.setdefault("events", {}).setdefault(time.strftime("%Y-%m-%d"), {})
    today["runs"] = today.get("runs", 0) + 1
    today["wins"] = today.get("wins", 0) + bool(reached_any)
    today["new_levels"] = today.get("new_levels", 0) + (new_level and key in entry["solved"])
    today["stars"] = today.get("stars", 0) + max(0, gains["stars"])
    if new_level and key in entry["solved"] and any("paint" in v for v in s.get("variants", ())):
        feed(f"🎨 {p['name']} painted {s['name']}!")   # the class screen's feed
    hunt = planet_class_settings["challenge"] or {}
    return {"stars": shown_stars(key, run_stars), "in_race": in_race,
            "bug_clue": hunt.get("clue") if hunt.get("key") == key and not reached_any
            and entry["misses"].get(key, 0) >= BUG_CLUE_AFTER else None, "best": shown_stars(key, stars), "new_stars": new_stars,
            "first_try": bool(first_try and reached_any), "rank_up": rank_up,
            "zone_cleared": cleared, "trophy": trophy,
            "missions_done": [{"icon": MISSIONS[k][0], "text": MISSIONS[k][1]} for k in done_now],
            "badges": earned, "record": record, "found": found, "candy": candy,
            "unlocked": [{"slot": i["slot"], "key": i["key"], "name": i["name"],
                          "rarity": i["rarity"]} for i in unlocked],
            "total_stars": star_count(entry),
            "misses": entry["misses"].get(key, 0),   # runs in a row that didn't get there
            "helpers": planet_helpers(p, key) if entry["misses"].get(key, 0) >= help_after()
            and key not in entry["solved"] else [],
            "can_skip": can_skip(p, key), "closer": closer,
            "can_together": can_together(p, key), "together": bool(helped and reached_any),
            "own_way": own_way,
            "challenge_place": challenge_place(p, key, reached_any)}


def looks_for_houses(code):
    """Does the code check look(...) against "house" or "haunted"?"""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare):
            sides = [n.left] + n.comparators
            if any(isinstance(x, ast.Call) and getattr(x.func, "id", "") == "look" for x in sides) \
                    and any(isinstance(x, ast.Constant) and x.value in ("house", "haunted") for x in sides):
                return True
    return False


def says_boo(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    return any(isinstance(n, ast.Call) and getattr(n.func, "id", None) == "print"
               and any(isinstance(a, ast.Constant) and isinstance(a.value, str)
                       and "boo" in a.value.lower() for a in n.args)
               for n in ast.walk(tree))


def halloween_rewards(p, entry, key, code, run, badge):
    """A Halloween night run: bank its candy (unless the rover was spooked
    and dropped it) and give out the Halloween badges. Returns the candy
    news for the celebration: this run's haul, the bag before and after."""
    before = candy_total(entry)
    bag = entry.setdefault("candy", {})
    dropped = bool(run.get("spooked"))
    if not dropped and run["candy"] > bag.get(key, 0):
        bag[key] = run["candy"]
    if run["houses"][0]:
        badge("h_knock")
    if dropped:
        badge("h_boo")
    if run["reached"]:
        if looks_for_houses(code):
            badge("h_detector")
        if says_boo(code):
            badge("h_boo_print")
        if planet.find_site(key)[2]["variants"][0].get("ghosts"):
            badge("h_dodger")
        if key == "h10":
            badge("h_mansion")
        if key == planet.HALLOWEEN_ORDER[-1]:
            badge("h_witch")
    if halloween_stars(entry) == 3 * len(planet.HALLOWEEN_ORDER):
        badge("h_king")
    after = candy_total(entry)
    if after >= 100 > before:
        feed(f"🍬 {p['name']} has 100 candy in the Halloween bag!")
    nxt = next((i for i in CANDY_ROAD if i["candy"] > after), None)
    return {"run": run["candy"], "dropped": dropped and run["candy"] > 0, "before": before,
            "total": after, "best": bag.get(key, 0),
            "next": nxt and {"name": nxt["name"], "slot": nxt["slot"], "candy": nxt["candy"]}}


def planet_set_look(p, data):
    """Fit the rover with garage items the student has unlocked."""
    entry = planet_entry(p)
    open_items = {(i["slot"], i["key"]) for i in garage_for(entry) if i["open"]}
    for slot in GARAGE_SLOTS:
        choice = str(data.get(slot, entry["look"].get(slot, "")))
        if (slot, choice) in open_items:
            entry["look"][slot] = choice
    # The camera head on the front can come off, to show more of the paint.
    if "nomast" in data:
        entry["look"]["nomast"] = bool(data["nomast"])
    # One earned badge to wear on the class screen, or none.
    if "showoff" in data:
        wear = data["showoff"]
        entry["showoff"] = wear if wear in entry["badges"] else None
    return entry["look"]

def planet_paint(p, data):
    """Run a Paint Shop program; with "wear", put the paint on the rover."""
    entry = planet_entry(p)
    code = code_in(data)[:planet.MAX_CODE]
    out = planet.paint_shop(code)
    entry["paint_code"] = code
    if data.get("wear") and not out["error"]:
        if out["art"] == planet.blank_art():
            out["error"] = 'Paint a square or two first, like  paint(3, 2, "red")'
        else:
            first = not entry["look"].get("art")
            entry["look"].update(art=out["art"], paint="mine")
            if first:
                feed(f"🎨 {p['name']} painted their own rover in the Paint Shop")
            if out["loops"] and "artist" not in entry["badges"]:
                entry["badges"].append("artist")
                icon, name, how = PLANET_BADGES["artist"]
                out["badge"] = {"icon": icon, "name": name, "how": how}
                feed(f"{icon} {p['name']} earned {name}")
    out["look"] = entry["look"]
    return out


# ---- 🌱 The Rover Farm: every student's own field, farmed by their code ---------
# The rules are in planet_farm.py. A farm is kept in the student's planet save,
# and is known to classmates by a handle, because a player's id is their login.
FARM_GAP = 0.6       # seconds between one student's farm days
FARM_SAVE = 4        # seconds between saves for farm days: 🔁 Auto runs one every few
farm_saved = [0.0]   # seconds for each student, and a save writes everyone's progress


def farm_of(p):
    entry = planet_entry(p)
    if "farm" not in entry:
        entry["farm"] = planet_farm.new_farm(zlib.crc32(p["id"].encode()))
    return entry["farm"]


def farm_handle(p):
    return f"{zlib.crc32(('farm:' + p['id']).encode()):08x}"


def farm_gear(p):
    """What a rover wears, to draw it on its farm."""
    entry = planet_entry(p)
    return {"look": entry["look"], "rover_name": entry.get("rover_name", "")}


def farm_record():
    """The class's best farm day: coins, and whose."""
    best = max(((((q.get("planet") or {}).get("farm") or {}).get("best", 0), q["name"])
                for q in players.values()), default=(0, ""))
    return {"coins": best[0], "name": best[1]} if best[0] else None


def farm_state(p):
    """A student's farm page: their farm, their rover, and whose farms to visit."""
    if not planet_class_settings["farm"]:
        return {"open": False, "name": p["name"]}
    entry, farm = planet_entry(p), farm_of(p)
    out = planet_farm.view(farm, star_count(entry), time.strftime("%Y-%m-%d"))
    out.update(farm_gear(p), open=True, name=p["name"], sound=planet_class_settings["sound"],
               class_farms=sorted(({"who": farm_handle(q), "name": q["name"]}
                                   for q in players.values()
                                   if q is not p and (q.get("planet") or {}).get("farm", {}).get("day")),
                                  key=lambda row: row["name"].lower()),
               record=farm_record())
    return out


def farm_badges(p, out):
    """Badges a farm day has just earned."""
    entry, farm = planet_entry(p), farm_of(p)
    earned = []
    if sum(out["picked"].values()):
        earned.append("farm_first")
    if sum(out["picked"].values()) >= 6 and {"for", "while"} & set(out["ideas"]):
        earned.append("farm_auto")
    if out["golden"]:
        earned.append("farm_gold")
    if farm["earned"] >= 1000:
        earned.append("farm_rich")
    if out["drilled"]:
        earned.append("farm_rock")
    if out["perfect"]:
        earned.append("farm_perfect")
    if out["giants"]:
        earned.append("farm_giant")
    if out["helper"] and sum(out["picked"].values()):
        earned.append("farm_team")
    new = []
    for key in earned:
        if key not in entry["badges"]:
            entry["badges"].append(key)
            icon, name, how = PLANET_BADGES[key]
            new.append({"icon": icon, "name": name, "how": how})
            feed(f"{icon} {p['name']} earned {name}")
    return new


def farm_run(p, data):
    """One farm day: run the student's program on their field."""
    if not planet_class_settings["farm"]:
        return {"open": False}
    entry, farm, now = planet_entry(p), farm_of(p), time.time()
    if now - (farm.get("last") or 0) < FARM_GAP:
        return {"wait": True}
    farm["last"] = entry["active"] = now
    record = farm_record() or {"coins": 0, "name": ""}
    helper = data.get("helper")
    out = planet_farm.run_day(farm, code_in(data), star_count(entry), time.strftime("%Y-%m-%d"),
                              helper if isinstance(helper, str) else None)
    out["badges"] = farm_badges(p, out)
    # A new class record. The class screen hears when it changes hands.
    out["record"] = bool(record["coins"]) and farm["best"] > record["coins"]
    if out["record"] and record["name"] != p["name"]:
        feed(f"🏆 {p['name']} set a farm record: 🪙 {farm['best']:,} in one day")
    # A farm job done is news for the class screen (the first, pressing Run, isn't).
    if out["jobs"] and farm["job"] > 1:
        n = len(planet_farm.JOBS)
        feed(f"🌱 {p['name']} finished every farm job!" if farm["job"] >= n else
             f"🌱 {p['name']} finished farm job {farm['job']} of {n}: {out['jobs'][-1]['title']}")
    if out["quota"]:
        feed(f"🗓 {p['name']} filled this week's farm quota: {out['quota']['need']} {planet_farm.plural(out['quota']['crop'])}")
    if out["order"] and out["order"].get("crate") and out["order"]["crate"].get("key"):
        feed(f"🎁 {p['name']} found a {out['order']['crate']['name'].lower()} in a farm crate")
    if out["frames"]:
        yard = planet_farm.yard(farm)
        farm_days.append({
            "n": (farm_days[-1]["n"] + 1) if farm_days else 1, "at": now, "id": p["id"], "name": p["name"],
            "look": dict(entry["look"]), "code": farm["code"][:TRY_CODE_MAX], "day": farm["day"],
            "w": yard["w"], "h": yard["h"], "start": out["start"], "decor": yard["decor"],
            "icons": {key: c["icon"] for key, c in planet_farm.CROPS.items()},
            "days": {key: c["days"] for key, c in planet_farm.CROPS.items()},
            # Just their own rover: the class screen draws one.
            "frames": [f for f in out["frames"] if not f.get("r")], "prints": out["prints"], "end": out["end"],
            "coins": out["income"] + out["bonus"] + out["perfect"]})
        del farm_days[:-FARM_DAYS_KEPT]
    out["farm"] = farm_state(p)
    return out


def farm_buy(p, data):
    if not planet_class_settings["farm"]:
        return {"open": False}
    farm = farm_of(p)
    if data.get("kind") == "order":
        why = planet_farm.skip_order(farm, time.strftime("%Y-%m-%d"))
        out = {"error": why} if why else {}
    else:
        out = planet_farm.buy(farm, str(data.get("kind", "")), str(data.get("key", "")),
                              time.strftime("%Y-%m-%d"))
    out["farm"] = farm_state(p)
    return out


def farm_visit(p, who):
    """A classmate's farm, to look at: their field, their yard and their rover."""
    q = next((q for q in players.values() if farm_handle(q) == who), None)
    if not q or not (q.get("planet") or {}).get("farm") or not planet_class_settings["farm"]:
        return {"error": "That farm isn't there any more."}
    return {**planet_farm.yard(farm_of(q)), **farm_gear(q), "name": q["name"],
            "icons": {key: c["icon"] for key, c in planet_farm.CROPS.items()},
            "days": {key: c["days"] for key, c in planet_farm.CROPS.items()}}


def farm_class():
    """Every farm, for the teacher: how big, how well it earns, and which ideas
    its program uses."""
    rows = []
    for q in players.values():
        farm = (q.get("planet") or {}).get("farm")
        if farm and farm["day"]:
            w, h = planet_farm.FIELDS[farm["field_level"]][:2]
            rows.append({"id": q["id"], "name": q["name"], "days": farm["day"], "field": f"{w}×{h}",
                         # Farming in this lesson, for Mission Control's "Worth a visit".
                         "recent": time.time() - (farm.get("last") or 0) < 20 * 60,
                         "best": farm["best"], "coins": farm["coins"],
                         # Counted from 1, as the student's job card says it.
                         "job": min(farm["job"] + 1, len(planet_farm.JOBS)), "jobs": len(planet_farm.JOBS),
                         "jobs_done": farm["job"] >= len(planet_farm.JOBS),
                         "job_days": farm["job_tries"] if farm["job"] < len(planet_farm.JOBS) else 0,
                         "ideas": farm["ideas"], "lines": planet.code_lines(farm["code"])})
    return sorted(rows, key=lambda row: row["name"].lower())


PRESETS = 4   # saved looks a student can keep


def planet_presets(p, data):
    """Saved looks: "save" keeps what the rover wears in a slot, "wear" puts a
    slot's look back on (only what's still unlocked), "clear" empties one."""
    entry = planet_entry(p)
    presets = entry.setdefault("presets", [None] * PRESETS)
    slot = data.get("slot")
    if not isinstance(slot, int) or not 0 <= slot < PRESETS:
        return {"error": "No such slot."}
    if "save" in data:
        presets[slot] = dict(entry["look"])
    elif "clear" in data:
        presets[slot] = None
    elif "wear" in data and presets[slot]:
        saved = presets[slot]
        if saved.get("art"):   # their Paint Shop painting from then
            entry["look"]["art"] = saved["art"]
        planet_set_look(p, dict(saved, nomast=bool(saved.get("nomast"))))
    return {"presets": presets, "look": entry["look"]}


# The Rover Lounge: a room the teacher opens, where everyone's rovers hang out
# together and show off. It's for play, so it's kept in memory only: a restart
# leaves it closed, and nothing in it earns or counts anything. Rovers are
# known by a seat number here, because a player's id works as their login.
LOUNGE_COLS, LOUNGE_ROWS = 14, 9   # the room's size in squares (LOUNGE in planet_lounge.js too)
LOUNGE_FLOOR = 3                   # the rows above this are the wall and stage
LOUNGE_GONE = 5                    # seconds of silence before a rover has left
LOUNGE_EVENTS = 60                 # moments kept for the room's next polls
LOUNGE_ACTS = ("honk", "dance", "wave", "spin", "jump")
LOUNGE_CHEERS = ("👏", "🔥", "⭐", "🤩", "❤️")
LOUNGE_EMOTES = ("😂", "😎", "🥳", "🙌", "🤖", "😴")
LOUNGE_KICK = 7                    # the fastest the ball can go, in squares a second
STAGE_ROLL = .8                    # seconds to roll onto the stage, and off again
GARAGE_ITEM = {(item["slot"], item["key"]): item for item in GARAGE}


def lounge_empty():
    return {"open": False, "here": {}, "events": [], "seq": 0, "seats": 0,
            "stage": None, "queue": [], "ball": {"x": 7, "y": 6.2, "vx": 0, "vy": 0, "n": 0, "at": 0}}


planet_lounge = lounge_empty()


def lounge_set(on):
    """Open the room, or close it and clear everyone out."""
    planet_lounge.update(lounge_empty(), open=bool(on))


def lounge_keep_up():
    """Rovers that went quiet have left. A show that's over gives the stage to
    the next in the queue."""
    lounge, now = planet_lounge, time.time()
    for pid in [k for k, r in lounge["here"].items()
                if k not in players or now - r["seen"] > LOUNGE_GONE]:
        del lounge["here"][pid]
    lounge["queue"] = [pid for pid in lounge["queue"] if pid in lounge["here"]]
    stage = lounge["stage"]
    if stage and (now >= stage["until"] or stage["pid"] not in lounge["here"]):
        stage = lounge["stage"] = None
    if not stage and lounge["queue"]:
        pid = lounge["queue"].pop(0)
        show = planet_entry(players[pid]).get("show") or planet.rover_show(planet.SHOW_BASIC)["steps"]
        lounge["seq"] += 1
        lounge["stage"] = {"pid": pid, "n": lounge["seq"], "steps": show, "start": now,
                           "until": now + 2 * STAGE_ROLL + sum(s[1] for s in show)}


def lounge_tag(q):
    """The name over a rover: "Zoomer · Mia", or just "Mia"."""
    rover = planet_entry(q).get("rover_name")
    return f"{rover} · {q['name']}" if rover else q["name"]


def lounge_row(q, spot):
    """One rover for the room: what it looks like and what's on its card. No
    stars or scores: this room is for the rovers, not for comparing kids."""
    entry = planet_entry(q)
    look = entry["look"]
    worn = [GARAGE_ITEM[kv] for kv in look.items() if kv in GARAGE_ITEM]
    best = max(worn, key=lambda i: RARITIES.index(i["rarity"]), default=None)
    pet = GARAGE_ITEM.get(("pet", look.get("pet")))
    badge = PLANET_BADGES[entry["showoff"]] if entry["showoff"] else None
    return {"seat": spot["seat"], "x": spot["x"], "y": spot["y"], "tag": lounge_tag(q), "look": look,
            "best": best and {"name": best["name"], "rarity": best["rarity"]},
            "pet": pet["name"] if pet and look.get("pet") != "nopet" else None,
            "badge": badge and {"icon": badge[0], "name": badge[1]}}


def lounge_view(p, after):
    """The room as one student sees it, and the moments since their last look.
    Asking is what keeps a rover in the room."""
    lounge = planet_lounge
    if not lounge["open"]:
        return {"open": False}
    spot = None
    if p:           # the class screen asks with no student, and has no rover
        spot = lounge["here"].get(p["id"])
        if not spot:
            # These steps keep a whole class at least a square apart.
            seat = lounge["seats"] = lounge["seats"] + 1
            spot = lounge["here"][p["id"]] = {"seat": seat, "x": 1.2 + seat * 5.3 % 11.6, "y": 3.6 + seat * 3.1 % 4.6,
                                              "seen": 0, "acted": 0, "kicked": 0}
        spot["seen"] = time.time()
    lounge_keep_up()
    stage = lounge["stage"]
    ball = lounge["ball"]
    return {"open": True, "you": spot and spot["seat"], "seq": lounge["seq"],
            "cheers": LOUNGE_CHEERS, "emotes": LOUNGE_EMOTES,
            "ball": dict(ball, ago=round(time.time() - ball["at"], 2)),
            "trophies": [{"name": level["name"], "won": i in planet_class_settings["team_wins"],
                          "best": planet_class_settings["team_best"].get(str(i)),
                          "chapter": planet_team.CHAPTERS.index(planet_team.chapter_of(i))}
                         for i, level in enumerate(planet_team.LEVELS)],
            "rovers": [lounge_row(players[k], r) for k, r in lounge["here"].items()],
            "events": [e for e in lounge["events"] if isinstance(after, int) and e["n"] > after],
            "stage": stage and {"n": stage["n"], "seat": lounge["here"][stage["pid"]]["seat"],
                                "tag": lounge_tag(players[stage["pid"]]), "steps": stage["steps"],
                                "roll": STAGE_ROLL, "ago": round(time.time() - stage["start"], 2)},
            "queue": [lounge["here"][k]["seat"] for k in lounge["queue"]]}


def lounge_event(spot, kind, **more):
    """A moment everyone in the room sees, about one a second from each rover."""
    now = time.time()
    if now - spot["acted"] < 1:
        return
    spot["acted"] = now
    planet_lounge["seq"] += 1
    planet_lounge["events"].append(dict(more, n=planet_lounge["seq"], seat=spot["seat"], kind=kind))
    del planet_lounge["events"][:-LOUNGE_EVENTS]


def lounge_number(value, low, high):
    """A place in the room, or None if it isn't a real number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return round(max(low, min(high, value)), 2)


def lounge_show(p, data):
    """Try a show's code, or keep it for the stage. Coding a show is an extra:
    anyone can take the stage without one."""
    entry = planet_entry(p)
    code = entry["show_code"] = code_in(data)[:planet.MAX_CODE]
    out = planet.rover_show(code)
    if data.get("do") == "keep_show":
        if not out["error"] and not out["steps"]:
            out["error"] = "Your show doesn't do anything yet. Try a line like  spin()"
        if not out["error"]:
            entry["show"] = out["steps"]
    return out


def lounge_kick(spot, data):
    """A rover bumped the ball. Pages work out where it rolls from here."""
    now, ball = time.time(), planet_lounge["ball"]
    x = lounge_number(data.get("x"), .3, LOUNGE_COLS - .3)
    y = lounge_number(data.get("y"), LOUNGE_FLOOR + .3, LOUNGE_ROWS - .3)
    vx = lounge_number(data.get("vx"), -LOUNGE_KICK, LOUNGE_KICK)
    vy = lounge_number(data.get("vy"), -LOUNGE_KICK, LOUNGE_KICK)
    if None not in (x, y, vx, vy) and now - spot["kicked"] >= .25:
        spot["kicked"] = now
        ball.update(x=x, y=y, vx=vx, vy=vy, n=ball["n"] + 1, at=now)


def lounge_act(p, data):
    """Something a student does in the room. Returns the room as they now see it."""
    lounge, what = planet_lounge, data.get("do")
    if not lounge["open"]:
        return {"open": False}
    if what in ("try_show", "keep_show"):
        return lounge_show(p, data)
    spot = lounge["here"].get(p["id"])
    if spot:
        if what == "move":
            x = lounge_number(data.get("x"), .5, LOUNGE_COLS - .5)
            y = lounge_number(data.get("y"), LOUNGE_FLOOR, LOUNGE_ROWS - .5)
            if x is not None and y is not None:
                spot.update(x=x, y=y)
        elif what in LOUNGE_ACTS:
            lounge_event(spot, what)
        elif what == "emote" and data.get("emote") in LOUNGE_EMOTES:
            lounge_event(spot, "emote", emote=data["emote"])
        elif what == "kick":
            lounge_kick(spot, data)
        elif what == "cheer" and data.get("cheer") in LOUNGE_CHEERS:
            to = next((k for k, r in lounge["here"].items() if r["seat"] == data.get("to")), None)
            if to and to != p["id"]:
                lounge_event(spot, "cheer", to=data["to"], cheer=data["cheer"], tag=p["name"])
        elif what == "stage":
            on_stage = lounge["stage"] and lounge["stage"]["pid"] == p["id"]
            if not on_stage and p["id"] not in lounge["queue"]:
                lounge["queue"].append(p["id"])
    return lounge_view(p, data.get("after"))


# The Team Mission: the whole class on one map, live. The teacher opens it, and
# the rules are in planet_team.py. Like the lounge it's in memory only, earns
# nothing, and knows rovers by seat because a player's id works as their login.
# Pages long-poll, so a push shows up on every screen straight away.
TEAM_GONE = 5      # seconds of silence before a rover has left
TEAM_WAIT = 2      # the longest a page's question waits for news
TEAM_STEP = .08    # the quickest a rover can take steps, a bit under the page's own pace
TEAM_PAUSE = 10    # seconds to enjoy a finished level before the next one
TEAM_SHOUT_GAP = 2.5   # seconds between one rover's shouts
TEAM_CODE_GAP = 1      # seconds between one rover's programs
BUG_CLUE_AFTER = 2     # misses in a row on a bug hunt before the clue comes
team_news = threading.Condition()
team_room = {"open": False, "here": {}, "seats": 0, "seq": 0, "roster": 0,
             "mission": planet_team.Mission(planet_team.HUB), "helper": False}


def team_changed():
    team_room["seq"] += 1
    with team_news:
        team_news.notify_all()


def team_set(on):
    """Open or close the room. Closing keeps the mission, so a slip of the
    switch costs nothing."""
    team_room["open"] = bool(on)
    team_changed()


def team_restart(level=planet_team.HUB):
    """A fresh map, or the hub. Everyone here rolls back onto the lander."""
    room, now = team_room, time.time()
    room["mission"] = planet_team.Mission(level)
    for pid, spot in room["here"].items():
        spot["last"] = None
        if pid in players and now - spot["seen"] <= TEAM_GONE:
            room["mission"].enter(spot["seat"], now)
    team_helper(room["helper"])
    team_changed()


def team_helper(on):
    """The teacher's helper rover: for trying the mission alone, or a very
    small class. A level it helped on earns no trophy or class best."""
    room, mission = team_room, team_room["mission"]
    room["helper"] = bool(on)
    if on and planet_team.HELPER not in mission.rovers:
        mission.helped = True
        mission.enter(planet_team.HELPER, time.time())
        mission.helper_step()
    elif not on:
        mission.rovers.pop(planet_team.HELPER, None)
    room["roster"] += 1
    team_changed()


def team_next():
    """On to the next level of the chapter, or back to the hub after its
    last one. Says what it did, for the teacher."""
    mission = team_room["mission"]
    if mission.hub:
        return "The class is on the hub. They pick a level by driving onto it, or pick one for them above."
    level = planet_team.after(mission.level)
    team_restart(level)
    if level == planet_team.HUB:
        return (f"That was the last level of {planet_team.chapter_of(mission.level)['name']}. "
                f"The class is back on the hub to pick what's next.")
    return f"The class has moved on to {planet_team.LEVELS[level]['name']}."


def team_next_in():
    """Seconds until the next level (or the hub) comes, or 0 if nothing's won."""
    mission = team_room["mission"]
    if not mission.won:
        return 0
    return max(0, math.ceil(mission.won + TEAM_PAUSE - time.time()))


def team_keep_up():
    """Rovers that went quiet have left, and a finished level moves on."""
    room, now = team_room, time.time()
    mission = room["mission"]
    for pid, spot in room["here"].items():
        if spot["seat"] in mission.rovers and (pid not in players or now - spot["seen"] > TEAM_GONE):
            spot["last"] = mission.leave(spot["seat"])
            room["roster"] += 1
            team_changed()
    if room["helper"] and not mission.won and mission.helper_step():
        team_changed()
    if mission.hub:
        was = mission.choice and mission.choice[0]
        chosen = mission.vote(now)
        if chosen is not None:
            team_restart(chosen)
        elif was != (mission.choice and mission.choice[0]):
            team_changed()
        return
    before = mission.won
    mission.check_win(now)
    if mission.won != before:
        team_changed()
        wins, best = planet_class_settings["team_wins"], planet_class_settings["team_best"]
        if not mission.forced and not mission.helped:          # a win the class earned: a trophy
            if mission.level not in wins:
                wins.append(mission.level)
            secs, old = round(mission.won - mission.began), best.get(str(mission.level))
            if old is None or secs < old:
                mission.record = old - secs if old else "first"
                best[str(mission.level)] = secs
            save_state()
    if mission.won and team_next_in() == 0:
        team_next()


def team_row(q, spot):
    entry = planet_entry(q)
    name = q["name"]   # a cut name says it was cut
    return {"seat": spot["seat"], "tag": name if len(name) <= 10 else name[:9] + "…", "look": entry["look"]}


def team_view(p, query):
    """The map as one student sees it (or the class screen, with no student).
    Asking is what keeps a rover on the map. The map itself and everyone's
    looks are big, so they only come when the page doesn't have them yet."""
    room = team_room
    if not room["open"]:
        return {"open": False}
    now, spot = time.time(), None
    if p:
        spot = room["here"].get(p["id"])
        if not spot:
            room["seats"] += 1
            spot = room["here"][p["id"]] = {"seat": room["seats"], "seen": now, "stepped": 0, "shouted": 0, "last": None}
        spot["seen"] = now
        if spot["seat"] not in room["mission"].rovers:
            room["mission"].enter(spot["seat"], now, spot["last"])
            room["roster"] += 1
            team_changed()
    team_keep_up()
    mission = room["mission"]
    out = dict(mission.view(now), open=True, you=spot and spot["seat"], seq=room["seq"],
               roster=room["roster"], next_in=team_next_in(),
               best=planet_class_settings["team_best"].get(str(mission.level)),
               mine=spot and mission.your_job(spot["seat"]),
               next_hub=bool(mission.won) and planet_team.after(mission.level) == planet_team.HUB)
    if mission.hub:
        out.update(wins=planet_class_settings["team_wins"], bests=planet_class_settings["team_best"])
    if query.get("level", [""])[0] != str(mission.level):
        out["map"] = list(mission.map)
        if mission.mural:
            out["paint"] = list(planet_team.LEVELS[mission.level]["paint"])
    if query.get("roster", [""])[0] != str(room["roster"]):
        out["people"] = [team_row(players[k], s) for k, s in room["here"].items() if s["seat"] in mission.rovers]
        if room["helper"]:
            out["people"].append({"seat": planet_team.HELPER, "tag": "🤖 Helper", "look": {}})
    return out


def team_ask(query):
    """A page asks for the map. With `after` it waits a little for news."""
    after = query.get("after", [""])[0]
    if team_room["open"] and after.isdigit() and int(after) == team_room["seq"]:
        with team_news:
            team_news.wait(TEAM_WAIT)
    with lock:
        pid = query.get("id", [""])[0]
        if pid and pid not in players:
            return {"error": "join"}
        return team_view(players.get(pid), query)


def team_act(p, data):
    """Something a student does on the map. Returns the map as they now see it."""
    room, what = team_room, data.get("do")
    if not room["open"]:
        return {"open": False}
    spot, now, tip, program = room["here"].get(p["id"]), time.time(), None, None
    mission = room["mission"]
    if spot and spot["seat"] in mission.rovers and not mission.won:
        if what == "move" and data.get("way") in planet_team.WAYS and now - spot["stepped"] >= TEAM_STEP:
            spot["stepped"] = now
            tip = mission.move(spot["seat"], data["way"], p["name"][:10], now)
            team_changed()
        elif what == "home":
            mission.go_home(spot["seat"])
            team_changed()
        elif what == "shout" and data.get("key") in planet_team.SHOUTS and now - spot["shouted"] >= TEAM_SHOUT_GAP:
            spot["shouted"] = now
            mission.shout(spot["seat"], data["key"], now)
            team_changed()
        elif what == "code" and now - spot.get("coded", 0) >= TEAM_CODE_GAP:
            spot["coded"] = now
            program = planet_team.fly(mission, spot["seat"], code_in(data)[:planet.MAX_CODE + 1])
    out = team_view(p, {"level": [str(data.get("level"))], "roster": [str(data.get("roster"))]})
    if tip is not None:
        out["tip"] = tip
    if program:
        out["program"] = program
    return out


# 🔮 Predict it: the class votes on how far a program drives, then watches it.
# In memory only, and it earns nothing. Votes are counted without names.
predict_room = {"n": 0, "q": None, "votes": {}, "revealed": False}
PREDICT_RECENT = 300    # seconds since a student's page last asked, to count them as here


def predict_open(number):
    """The teacher opens a question, or closes the room with anything else."""
    room = predict_room
    number = str(number)
    if not number.isdigit() or int(number) >= len(planet_predict.QUESTIONS):
        room.update(q=None, votes={}, revealed=False)
        return "Predict it is closed."
    room.update(n=room["n"] + 1, q=int(number), votes={}, revealed=False)
    return "The question is on every student's screen. Press Reveal when they've voted."


def predict_public(p=None):
    """What a student's page gets: no answer until it's revealed. A student's
    own vote comes back too, so a page that reloads still shows their answer;
    the class screen asks with nobody, so no vote goes to it."""
    room = predict_room
    if room["q"] is None:
        return None
    code, options = planet_predict.QUESTIONS[room["q"]]
    out = {"n": room["n"], "code": code.strip(), "options": options, "revealed": room["revealed"]}
    if room["revealed"]:
        out["answer"] = len(planet_predict.play(code)) - 1
    if p is not None:
        out["voted"] = room["votes"].get(p["id"])
    return out


def predict_view():
    """What the class screen gets. How the vote is going stays hidden until
    the reveal, so nobody just copies the crowd."""
    room, now = predict_room, time.time()
    out = predict_public() or {}
    out.update(field=[planet_predict.FIELD_ROWS, planet_predict.FIELD_COLS], voted=len(room["votes"]),
               here=sum(now - q.get("planet", {}).get("pinged", 0) < PREDICT_RECENT for q in players.values()))
    if room["q"] is not None and room["revealed"]:
        out["path"] = planet_predict.play(planet_predict.QUESTIONS[room["q"]][0])
        out["tally"] = {str(n): sum(v == n for v in room["votes"].values()) for n in out["options"]}
    return out


def predict_vote(p, data):
    room = predict_room
    open_now = room["q"] is not None and not room["revealed"]
    if open_now and data.get("choice") in planet_predict.QUESTIONS[room["q"]][1]:
        room["votes"][p["id"]] = data["choice"]
    return {"voted": room["votes"].get(p["id"])}


def planet_typing(p, key, code):
    """What a student has in the editor right now, for the projector. A new
    site puts the rover back on its start square."""
    entry = planet_entry(p)
    now = entry["now"] if entry["now"] and entry["now"]["site"] == key else {"site": key}
    entry["now"] = dict(now, code=str(code)[:planet.MAX_CODE])
    entry["typed"] = int(time.time())   # for the teacher: working, or idle?


def planet_save_function(p, code):
    """Keep one def for later sites. Returns an error for the student, or None."""
    entry = planet_entry(p)
    code = str(code).strip("\n")
    if len(code) > FUNCTION_MAX:
        return f"That function is too long to save: the limit is {FUNCTION_MAX} characters."
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return "This function has a mistake in it. Transmit to see where, fix it, then save it."
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        return "Save one function at a time: it starts with  def name():"
    name = tree.body[0].name
    others = [f for f in entry["functions"] if f["name"] != name]
    if len(others) >= FUNCTIONS_MAX:
        return f"You have {FUNCTIONS_MAX} saved functions. Remove one to make room."
    # Saving a function again updates it in place.
    at = next((i for i, f in enumerate(entry["functions"]) if f["name"] == name), len(others))
    others.insert(at, {"name": name, "code": code})
    entry["functions"] = others
    return None


def short_said(text, limit=200):
    """A run's message cut to whole sentences, for the teacher's table."""
    if len(text) <= limit:
        return text
    cut = text.rfind(". ", 0, limit)
    return text[:cut + 1] if cut > 0 else text[:limit - 1] + "…"


def planet_now(q, entry, frontier_key):
    """Where a student's rover is and what's in their editor, for the projector:
    the map is the one they see themselves, without any hidden rule."""
    now = entry["now"] or {"site": frontier_key,
                           "code": entry["code"].get(frontier_key, "")}
    key = now["site"] if planet.find_site(now["site"]) else frontier_key
    zi, zone, s = planet.find_site(key)
    if key == planet.UNCHARTED["key"]:
        grid = now.get("map") or planet.UNCHARTED_SAMPLE["map"]
    else:
        grid = planet_variant(q, key)["map"]
    pos = now.get("pos")
    if not pos:
        # The lander, or home where the rover starts there (Cargo Run).
        pos = next([r, c] for r, row in enumerate(grid) for c, ch in enumerate(row)
                   if ch in "SH")
    return {"site": key, "site_name": s["name"], "zone": zone["key"],
            "zone_name": zone["name"], "map": grid,
            "pos": pos, "end": now.get("end"), "code": now.get("code", ""),
            "said": now.get("said")}


def planet_spin_now():
    """Land the spinner on someone here who hasn't had a turn lately."""
    now = time.time()
    here = [q for q in players.values() if now - q.get("planet", {}).get("pinged", 0) < PREDICT_RECENT]
    if not here:
        return "Nobody is here to pick yet."
    fresh = [q for q in here if q["id"] not in planet_spin["had"]]
    if not fresh:
        planet_spin["had"].clear()
        fresh = here
    q = random.choice(fresh)
    planet_spin["had"].append(q["id"])
    planet_spin.update(n=planet_spin["n"] + 1, id=q["id"])
    return "🎲 Spinning on the class screen."


def planet_day_totals():
    """The whole class's day so far, for the class screen."""
    day = time.strftime("%Y-%m-%d")
    days = [q.get("planet", {}).get("events", {}).get(day) for q in players.values()]
    days = [d for d in days if d]
    return {"students": len(days), "runs": sum(d.get("runs", 0) for d in days),
            "wins": sum(d.get("wins", 0) for d in days),
            "new_levels": sum(d.get("new_levels", 0) for d in days)}


def planet_today():
    """Who played today and how far they got, for after class."""
    day, rows = time.strftime("%Y-%m-%d"), []
    for q in players.values():
        today = q.get("planet", {}).get("events", {}).get(day)
        if not today:
            continue
        now = (q["planet"].get("now") or {}).get("site")
        rows.append({"name": q["name"], "minutes": today.get("secs", 0) // 60, "runs": today.get("runs", 0),
                     "wins": today.get("wins", 0), "new_levels": today.get("new_levels", 0),
                     "stars": today.get("stars", 0),
                     # A younger class works in the practice parks: name the
                     # park site, not the main route's frontier. Otherwise the
                     # frontier is the next level they're on.
                     "on": now if now in planet.PRACTICE_ORDER + planet.SCHOOL_ORDER + planet.LESSON_ORDER
                           else planet.SITE_ORDER[planet_frontier(q)]})
    best = planet_class_settings["team_best"]
    return {"day": day, "students": sorted(rows, key=lambda row: (-row["minutes"], row["name"].lower())),
            "team_best": [{"name": level["name"], "secs": best[str(i)]}
                          for i, level in enumerate(planet_team.LEVELS) if str(i) in best]}


def planet_report():
    """Site by site, for after class: how many tried and cleared each site,
    its runs, who is still on it or skipped it, the hints each zone took, and
    what the game told students most often when they missed."""
    entries = [(q, planet_entry(q)) for q in players.values() if q.get("planet")]
    frontier = {q["id"]: planet.SITE_ORDER[planet_frontier(q)] for q, e in entries}
    # Where they last were, for "still on it or moved on". A practice site in
    # easy mode is not the main route's frontier.
    current = {q["id"]: now if (now := (e.get("now") or {}).get("site")) in planet.PRACTICE_ORDER + planet.SCHOOL_ORDER + planet.LESSON_ORDER
               else frontier[q["id"]] for q, e in entries}
    zones, sites = [], []
    # (A younger class does most of its coding on the practice sites.)
    practice = planet.PRACTICE_ZONES if planet_class_settings["easy"] else []
    for zone in practice + planet.road() + planet.LESSONS + planet.BUILD_ZONES + planet.HALLOWEEN_ZONES + planet.VOYAGE_ZONES:
        zones.append({"name": zone["name"], "hints": sum(e["hints"].get(zone["key"], 0)
                                                         for q, e in entries)})
        for s in zone["sites"]:
            key = s["key"]
            tried = [(q, e) for q, e in entries if e["runs"].get(key)]
            if not tried:
                continue
            runs = sorted(e["runs"][key] for q, e in tried)
            # Messages differ in their squares and ticks: group them without
            # the numbers, and show one real one.
            said = {}
            for q, e in tried:
                for t in e.get("tries", {}).get(key, []):
                    if t["end"] != "goal" and t.get("said"):
                        group = said.setdefault(re.sub(r"\d+", "#", t["said"]),
                                                {"text": t["said"], "tries": 0, "students": set()})
                        group["tries"] += 1
                        group["students"].add(q["name"])
            common = sorted(said.values(), key=lambda g: (-len(g["students"]), -g["tries"]))[:3]
            # The idea the level's answer uses, and how many cleared it with
            # that idea rather than a counted route.
            word = next((w for w in ("if", "while", "def", "for")
                         if re.search(rf"\b{w}\b", s.get("reference") or "")), None)
            cleared = [e for q, e in tried if key in e["solved"]]
            idea = word and {"word": word, "of": len(cleared),
                             "used": sum(bool(re.search(rf"\b{word}\b", e["code"].get(key, ""))) for e in cleared)}
            sites.append({
                "key": key, "name": s["name"], "zone": zone["name"],
                "tried": len(tried), "cleared": sum(key in e["solved"] for q, e in tried),
                "runs_median": runs[len(runs) // 2], "runs_most": runs[-1],
                # Tried and not cleared: still on it, or moved on (unlocked
                # by the teacher, or skipped).
                "not_cleared": [[q["name"], e["runs"][key], current[q["id"]] == key]
                                for q, e in tried if key not in e["solved"]],
                "skipped": [q["name"] for q, e in tried
                            if key in e.get("skipped", []) and key not in e["solved"]],
                "built": [q["name"] for q, e in tried if key in e.get("built", [])],
                "idea": idea,
                "said": [{"text": g["text"], "tries": g["tries"], "students": len(g["students"])}
                         for g in common]})
    return {"sites": sites, "zones": zones}


IDEA_BADGES = ("loop", "while", "if", "def", "variable")   # in the order the levels teach them
IDEA_WORDS = {"loop": "a for loop", "while": "a while loop", "if": "an if",
              "def": "a function of their own", "variable": "a variable"}


def planet_class():
    """The teacher's overview and the projector's class view: where everyone
    is, how stuck they are, their stars, their rover and code right now, and
    the class's recent moments."""
    rows = []
    for q in players.values():
        entry = q.get("planet")   # read only: don't start an entry for them
        if not entry:
            continue
        entry = planet_entry(q)
        frontier = planet_frontier(q)
        key = planet.SITE_ORDER[frontier]
        zi, zone, s = planet.find_site(key)
        now = planet_now(q, entry, key)
        here = now["site"]
        rows.append({"id": q["id"], "name": q["name"], "site": key,
                     "practice": here in planet.PRACTICE_ORDER,
                     "halloween": {"invited": bool(entry.get("invited")), "now": here in planet.HALLOWEEN_ORDER,
                                   "candy": candy_total(entry), "stars": halloween_stars(entry),
                                   "done": sum(k in entry["solved"] for k in planet.HALLOWEEN_ORDER)},
                     "practice_solved": sum(k in entry["solved"] for k in planet.PRACTICE_ORDER),
                     "school": {"now": here in planet.SCHOOL_ORDER,
                                "done": sum(k in entry["solved"] for k in planet.SCHOOL_ORDER)},
                     "voyage": {"now": here in planet.VOYAGE_ORDER,
                                "done": sum(k in entry["solved"] for k in planet.VOYAGE_ORDER)},
                     "misses": entry["misses"].get(here, 0),
                     "runs_now": entry["runs"].get(here, 0),
                     "stars_now": shown_stars(here, entry["stars"].get(here, [False] * 3)),
                     "at": frontier,   # sites behind them, unlocked ones included
                     "site_name": s["name"], "zone": zone["name"],
                     # The zone of the level they're on now (a practice park in easy mode).
                     "here_zone": (planet.find_site(here) or (0, zone))[1]["name"],
                     "solved": len(entry["solved"]),
                     "stars": star_count(entry),
                     "badges": len(entry["badges"]),
                     # The coding ideas they've won a level with, for the teacher's card.
                     "ideas": [k for k in IDEA_BADGES if k in entry["badges"]],
                     "look": entry["look"], "rover_name": entry.get("rover_name", ""),
                     # The rarest thing they're wearing, for their card's frame.
                     "flair": max((RARITY_OF.get(kv, "common") for kv in entry["look"].items()),
                                  key=RARITIES.index),
                     "showoff": PLANET_BADGES[entry["showoff"]][0] if entry["showoff"] else None,
                     "runs_here": entry["runs"].get(key, 0),
                     "runs_total": sum(entry["runs"].values()),
                     "hints": sum(entry["hints"].values()),
                     "uncharted": entry["uncharted"],
                     "now": now,
                     # Their last few tries where they are now, newest last.
                     "tries": entry.get("tries", {}).get(now["site"], []),
                     "active": entry["active"], "typed": entry.get("typed"),
                     # Their page is open now, for the class screen's crew.
                     "here": time.time() - entry.get("pinged", 0) < PREDICT_RECENT,
                     "played": planet_minutes(entry),
                     "skipped": [k for k in entry.get("skipped", []) if k not in entry["solved"]],
                     # Sites whose answer they built with the rover.
                     "together": list(entry.get("together", []))})
    rows.sort(key=lambda x: (x["at"], -x["runs_here"], x["name"].lower()))
    return {"students": rows, "sites": len(planet.SITE_ORDER),
            "practice_sites": len(planet.PRACTICE_ORDER),
            "voyage_sites": len(planet.VOYAGE_ORDER),
            "school_sites": len(planet.SCHOOL_ORDER),
            "zones": [z["name"] for z in planet.ZONES],
            "road": [z["name"] for z in planet.road()],   # with the schools in their places
            "practice_zones": [z["name"] for z in planet.PRACTICE_ZONES],
            "voyage_zones": [z["name"] for z in planet.VOYAGE_ZONES],
            "zone_keys": {z["name"]: z["key"] for z in planet.PRACTICE_ZONES + planet.road()
                          + planet.BUILD_ZONES + planet.HALLOWEEN_ZONES + planet.VOYAGE_ZONES},
            "halloween_sites": len(planet.HALLOWEEN_ORDER),
            "runs": planet_runs[-10:],
            "farm_days": [d for d in farm_days if time.time() - d["at"] < FARM_DAY_FRESH]
            if planet_class_settings["farm"] else [],
            "class": {"stars": class_stars(), "goals": CLASS_GOALS, "unlocks": CLASS_UNLOCKS,
                      "max": 3 * len(planet.SITE_ORDER) * max(1, len(rows))},
            "feed": planet_feed[-12:]}


def unlocked_frontier(p, wi=None):
    """Highest maze index this player may enter in world `wi`: the first one
    they haven't solved yet, OR further if the teacher unlocked ahead from the
    admin page. So mazes 0..frontier are open, everything past it is locked
    until they beat the level in front of it (or a teacher unlocks it)."""
    if wi is None:
        wi = p["world"]
    if is_ej(p):
        return len(WORLDS[wi]["mazes"]) - 1
    i = 0
    while bkey(wi, i) in p["best"]:
        i += 1
    return max(i, p.get("unlocked", {}).get(str(wi), 0))


def level_scores(wi, mi, limit=5):
    """Code-golf ranking for one maze: who solved it in the fewest characters."""
    k = bkey(wi, mi)
    rows = [{"name": q["name"], "color": q["color"], "chars": q["chars"][k],
             "lines": q["best"][k]}
            for q in players.values() if k in q["best"]]
    rows.sort(key=lambda x: (x["chars"], x["name"].lower()))
    return rows[:limit]


def overview():
    """Everything the teacher's big screen needs: every student, live."""
    people = []
    for q in players.values():
        # In a fogged world the big screen shows each student only the squares
        # their own lamp has found. Otherwise the projector hands the whole
        # blackout map to everyone in the room.
        view = None
        if is_fogged(q["world"], q["maze"]):
            seen = seen_set(q, q["world"], q["maze"])
            seen.add((q["row"], q["col"]))
            view = fog_maze(mazes_of(q)[q["maze"]], seen)
        people.append({
            "maze_view": view,
            "id": q["id"], "name": q["name"], "color": q["color"],
            "world": q["world"], "world_name": WORLDS[q["world"]]["name"],
            "maze": q["maze"], "maze_num": q["maze"] + 1,
            "maze_count": len(mazes_of(q)),
            "row": q["row"], "col": q["col"], "dir": q["dir"],
            "solved": solved_count(q), "chars": total_chars(q),
            "lines": total_lines(q),
            "cleared": cleared(q), "code": q["code"],
            "rally": [{"name": lg["name"], "unlocked": lg["unlocked"],
                       "solved": (lg["best"] or {}).get("solved", 0),
                       "stars": (lg["best"] or {}).get("stars", 0),
                       "tracks": lg["tracks"]}
                      for lg in rally_summary(q)],
            "rally_hints": rally_hints_used(q),
            "cycles": cycles_summary(q),
        })
    people.sort(key=lambda x: (x["world"], x["name"].lower()))
    # A fogged world's mazes are sent blanked out — the screen draws those from
    # each student's own `maze_view` instead, and nobody can read the map out of
    # this response.
    return {"worlds": [{"name": w["name"],
                        "mazes": [fog_maze(m, set()) for m in w["mazes"]]
                                 if w.get("fog") else w["mazes"]}
                       for w in WORLDS],
            "maze_count": len(WORLDS[DEFAULT_WORLD]["mazes"]),
            "players": people, "scoreboard": scoreboard()}


def world_summaries(p):
    """One line per world for the player's world switcher."""
    return [{"index": i, "name": w["name"], "blurb": w["blurb"],
             "count": len(w["mazes"]), "solved": solved_in_world(p, i),
             "frontier": unlocked_frontier(p, i)}
            for i, w in enumerate(WORLDS)]


def state_for(p):
    """The game as seen by player p: their maze + everyone on that same maze."""
    wi, mi = p["world"], p["maze"]
    mazes = mazes_of(p)
    here = [
        {"id": q["id"], "name": q["name"], "color": q["color"],
         "row": q["row"], "col": q["col"], "dir": q["dir"]}
        for q in players.values() if q["world"] == wi and q["maze"] == mi
    ]
    # In a fogged world the browser is only ever told the part of the map this
    # player has lit — the rest genuinely isn't in the page, so there's nothing
    # to peek at, and no map to paste anywhere. Classmates standing in the dark
    # are hidden too, or you could read the maze off where they're walking.
    fog = is_fogged(wi, mi)
    view = mazes[mi]
    if fog:
        seen = seen_set(p, wi, mi)
        seen.add((p["row"], p["col"]))
        view = fog_maze(view, seen)
        here = [q for q in here if (q["row"], q["col"]) in seen]
    # `best` is handed over already narrowed to this world, keyed by maze index,
    # so the level bar can look levels up directly.
    best_here = {i: p["best"][bkey(wi, i)]
                 for i in range(len(mazes)) if bkey(wi, i) in p["best"]}
    chars_here = {i: p["chars"][bkey(wi, i)]
                  for i in range(len(mazes)) if bkey(wi, i) in p["chars"]}
    level_infos = WORLDS[wi].get("levels") or [
        {"title": f"Maze {i + 1}", "chapter": f"Level {i + 1}",
         "brief": WORLDS[wi]["blurb"], "objective": "Reach the exit.",
         "concepts": [], "starter": ""}
        for i in range(len(mazes))
    ]
    return {
        "maze": view,
        "fog": fog,
        "maze_index": mi,
        "maze_count": len(mazes),
        "world_index": wi,
        "world_name": WORLDS[wi]["name"],
        "quest_world_index": QUEST_WORLD,
        "is_quest": wi == QUEST_WORLD,
        "level_info": level_infos[mi],
        "level_infos": level_infos,
        "worlds": world_summaries(p),
        "players": here,
        "you": p["id"],
        "you_name": p["name"],     # so a reloaded page can restore its header
        "you_color": p["color"],
        "cleared": cleared(p),
        "is_last": mi + 1 >= len(mazes),
        "best": best_here,       # lines of this player's record run per maze
        "chars": chars_here,     # this player's fewest characters per maze
        "unlocked": unlocked_frontier(p),   # highest maze index they may enter
        "level_board": level_scores(wi, mi),  # top 5 shortest solutions here
        "scoreboard": scoreboard(),
    }


# ---------------------------------------------------------------------------
# Admin actions.
# ---------------------------------------------------------------------------
def admin_action(data):
    action = data.get("action")
    maze_num = int(data.get("maze", 1) or 1)
    wi = max(0, min(len(WORLDS) - 1, int(data.get("world", 1) or 1) - 1))
    name = WORLDS[wi]["name"]
    clamp = lambda n: max(0, min(len(WORLDS[wi]["mazes"]) - 1, n - 1))

    def unlock(q, idx):
        q.setdefault("unlocked", {})[str(wi)] = max(
            q["unlocked"].get(str(wi), 0), idx)

    if action == "reset_scores":
        for q in players.values():
            q["world"] = wi
            q["maze"] = 0
            q["best"] = {}
            q["unlocked"] = {}
            q["seen"] = {}      # fogged worlds go dark again too
            reset_to_start(q)
        return f"All scores reset — everyone starts at {name}, maze 1."
    if action == "clear":
        players.clear()
        return "All players removed."
    if action == "goto":
        idx = clamp(maze_num)
        for q in players.values():
            q["world"] = wi
            q["maze"] = idx
            reset_to_start(q)
        return f"Everyone sent to {name}, maze {idx + 1}."
    if action == "unlock_player":
        q = players.get(data.get("pid"))
        if not q:
            return "No such player."
        # A single student is unlocked inside whichever world they're in.
        wi, name = q["world"], WORLDS[q["world"]]["name"]
        idx = clamp(maze_num)
        unlock(q, idx)
        return f"Unlocked {name} maze {idx + 1} for {q['name']}."
    if action == "rally_unlock":
        q = players.get(data.get("pid"))
        if not q:
            return "No such player."
        locked = [i for i in range(len(RALLY_LEAGUES)) if not rally_unlocked(q, i)]
        if not locked:
            return f"{q['name']} already has every Bot Rally league."
        q["rally_unlocked"] = locked[0]
        return (f"Unlocked Bot Rally {RALLY_LEAGUES[locked[0]]['name']} "
                f"for {q['name']}.")
    if action == "unlock_all":
        idx = clamp(maze_num)
        for q in players.values():
            unlock(q, idx)
        return f"Unlocked everyone up to {name} maze {idx + 1}."
    if action == "planet_unlock":
        q = players.get(data.get("pid"))
        if not q:
            return "No such player."
        frontier = planet_frontier(q)
        if frontier + 1 >= len(planet.SITE_ORDER):
            return f"{q['name']} already has every Strange Planet site."
        planet_entry(q)["unlocked"] = frontier + 1
        key = planet.SITE_ORDER[frontier + 1]
        return (f"Unlocked Strange Planet site {key.upper()} "
                f"({planet.find_site(key)[2]['name']}) for {q['name']}.")
    if action == "planet_spotlight":
        q = players.get(data.get("pid"))
        entry = q and q.get("planet") and planet_entry(q)
        key = entry and (entry["now"] or {}).get("site")
        code = entry and key and entry["code"].get(key, "").strip()
        if not code:
            return "That student hasn't transmitted any code here yet."
        zi, zone, s = planet.find_site(key)
        planet_spotlight[0] = {"site": key, "site_name": s["name"], "zone": zone["name"],
                               "code": code, "done": key in entry["solved"]}
        return f"On the class screen: {q['name']}'s {key.upper()} code (without their name)."
    if action == "planet_spotlight_off":
        planet_spotlight[0] = None
        return "The class screen is back to the fleet."
    if action == "planet_remove":
        # Only their Strange Planet progress: the other games keep them.
        q = players.get(data.get("pid"))
        if not q or not q.pop("planet", None):
            return "No such student."
        return f"Removed {q['name']} from Strange Planet."
    if action == "planet_wipe_paint":
        # A Paint Shop paint the class screen shouldn't show: back to Moonstone.
        q = players.get(data.get("pid"))
        if not q or not q.get("planet"):
            return "No such student."
        entry = planet_entry(q)
        # Off the rover, and out of every saved look, so it can't come back.
        for look in [entry["look"]] + [x for x in entry.get("presets", []) if x]:
            look.pop("art", None)
            if look.get("paint") == "mine":
                look["paint"] = "bone"
        return f"Wiped {q['name']}'s Paint Shop paint."
    if action == "planet_wipe_name":
        q = players.get(data.get("pid"))
        if not q or not q.get("planet"):
            return "No such student."
        planet_entry(q)["rover_name"] = ""
        return f"Wiped {q['name']}'s rover name."
    if action == "planet_lounge":
        lounge_set(data.get("on"))
        return ("🛋 The Rover Lounge is open. A Lounge button comes up on students' screens."
                if planet_lounge["open"] else
                "The Rover Lounge is closed. Everyone is back on their level.")
    if action == "planet_team":
        team_set(data.get("on"))
        return ("🤝 The Team Mission is open. A Team Mission button comes up on students' screens."
                if team_room["open"] else
                "The Team Mission is closed. It stays just as it was until you open it again.")
    if action == "planet_team_restart":
        team_restart()
        return "The class is on the Mission Hub: they pick a level by driving onto it. Trophies in the lounge stay."
    if action == "planet_team_helper":
        team_helper(not team_room["helper"])
        return ("🤖 The helper rover is on the map. It stands on plates, and this level won't earn a trophy."
                if team_room["helper"] else "🤖 The helper rover has gone.")
    if action == "planet_team_doors":
        team_room["mission"].open_all()
        team_changed()
        return "Every door on this level is open and every crater is filled in."
    if action == "planet_team_next":
        return team_next()
    if action == "planet_halloween":
        # Halloween night out (for the students invited) or put away. What
        # students earned stays theirs either way.
        planet_class_settings["halloween"] = bool(data.get("on"))
        invited = sum(1 for q in players.values() if (q.get("planet") or {}).get("invited"))
        return (f"🎃 Halloween night is out for the {invited} student{'s' if invited != 1 else ''} "
                f"you've invited. Press 🎃 on a student's card to invite them."
                if planet_class_settings["halloween"] else
                "Halloween night is put away. Everything students earned there stays theirs.")
    if action == "planet_invite":
        q = players.get(data.get("pid"))
        if not q or not q.get("planet"):
            return "No such student."
        entry = planet_entry(q)
        entry["invited"] = bool(data.get("on", not entry.get("invited")))
        if not entry["invited"]:
            return f"{q['name']} is back to the main route (their Halloween candy is kept)."
        opened = "" if planet_class_settings["halloween"] else " Halloween night was off, so it's on now."
        planet_class_settings["halloween"] = True
        return f"🎃 Invited {q['name']} to Halloween night: it opens on their screen.{opened}"
    if action == "planet_invite_all":
        on = bool(data.get("on", True))
        names = [q for q in players.values() if q.get("planet")]
        for q in names:
            planet_entry(q)["invited"] = on
        if on:
            planet_class_settings["halloween"] = True
        return (f"🎃 Invited all {len(names)} students to Halloween night." if on else
                "Nobody is invited to Halloween night now (their candy is kept).")
    if action == "planet_together":
        planet_class_settings["together"] = bool(data.get("on"))
        return (f"🙌 Build it together is on: after {together_after()} misses in a row on a level, "
                f"the rover offers to build the answer with the student, who types it in. "
                f"It earns the level's first star only."
                if planet_class_settings["together"] else
                "🙌 Build it together is off. Students still get hints, classmates to ask, and Skip.")
    if action == "planet_blanks":
        planet_class_settings["blanks"] = bool(data.get("on"))
        return ("Scouted code now has a few words to finish." if planet_class_settings["blanks"]
                else "Scouted code now comes out whole, nothing to finish.")
    if action == "planet_bug":
        hunt = str(data.get("n", ""))
        if not hunt.isdigit() or int(hunt) >= len(planet.BUG_HUNTS):
            planet_class_settings["challenge"] = None
            return "No bug hunt now."
        key, what, code, _ = planet.BUG_HUNTS[int(hunt)]
        planet_class_settings["challenge"] = {"key": key, "done": [], "bug": code, "clue": what, "tag": f"{key}:{hunt}"}
        planet_race.update(key=key, runs={})
        feed(f"🐛 Bug hunt: {planet.find_site(key)[2]['name']}!")
        return f"Bug hunt set on {key.upper()}: {what}."
    if action == "planet_predict":
        return predict_open(data.get("n", ""))
    if action == "planet_predict_reveal":
        if predict_room["q"] is None:
            return "Pick a question first."
        predict_room["revealed"] = True
        return "Revealed. The rover is driving on the class screen."
    if action == "planet_race_board":
        planet_race["on_board"] = not planet_race["on_board"]
        return ("The race is on the class screen. Press Start the race there."
                if planet_race["on_board"] else "The race is off the class screen.")
    if action == "planet_spin":
        return planet_spin_now()
    if action == "planet_notice":
        words = TEACHER_NOTICES.get(data.get("what"))
        if not words:
            return "Unknown message."
        planet_notice.update(n=planet_notice["n"] + 1, what=data.get("what"), at=time.time(),
                             icon=words[0], title=words[1], text=words[2])
        return "Sent to every student's screen."
    if action == "planet_team_level":
        level = str(data.get("level", ""))
        if level in ("hub", str(planet_team.HUB)):
            team_restart()
            return "The class is on the Mission Hub: they pick a level by driving onto it."
        if not level.isdigit() or int(level) >= len(planet_team.LEVELS):
            return "Unknown level."
        team_restart(int(level))
        return f"The class has moved to {planet_team.LEVELS[int(level)]['name']}."
    if action == "planet_farm":
        planet_class_settings["farm"] = bool(data.get("on"))
        return ("🌱 The Rover Farm is open. A Farm button comes up on students' screens."
                if planet_class_settings["farm"] else
                "The Rover Farm is closed. Every farm is kept just as it was.")
    if action == "planet_maker":
        planet_class_settings["maker"] = bool(data.get("on"))
        return ("Students can make levels for each other now." if planet_class_settings["maker"]
                else "The Class Workshop is closed. Its levels are kept.")
    if action == "planet_maker_remove":
        maker_delete(str(data.get("level")))
        return "That level is gone."
    if action == "planet_challenge":
        key = str(data.get("site", ""))
        if key not in planet.SITE_ORDER:
            planet_class_settings["challenge"] = None
            return "No class challenge now."
        planet_class_settings["challenge"] = {"key": key, "done": []}
        planet_race.update(key=key, runs={})
        feed(f"🎯 Class challenge: {planet.find_site(key)[2]['name']}!")
        return f"Class challenge set: everyone can open {key.upper()} now."
    if action == "planet_sound":
        planet_class_settings["sound"] = bool(data.get("on"))
        return ("Sound now starts on for students who haven't chosen for themselves."
                if planet_class_settings["sound"] else "Sound now starts off. Students can still turn it on.")
    if action == "planet_warmup":
        planet_class_settings["warmup"] = bool(data.get("on"))
        return ("Warm-ups on: before a level with a new idea, students type its shape first."
                if planet_class_settings["warmup"] else "Warm-ups off: students go straight to the code.")
    if action == "planet_coach":
        # Letter by letter needs words to finish.
        planet_class_settings["coach"] = bool(data.get("on"))
        if planet_class_settings["coach"]:
            planet_class_settings["blanks"] = True
        return ("Scouted code is now finished letter by letter, on every site."
                if planet_class_settings["coach"] else
                "Letter-by-letter typing help is off (the practice sites keep it).")
    if action == "planet_easy":
        # The practice sites are drive by hand, then finish the words, so
        # easy mode turns the scouted-code blanks on.
        planet_class_settings["easy"] = bool(data.get("on"))
        if planet_class_settings["easy"]:
            planet_class_settings["blanks"] = planet_class_settings["coach"] = True
        return (f"Easy mode on: {len(planet.PRACTICE_ORDER)} practice sites that start "
                f"with driving by hand, classmates to ask after {EASY_HELP_AFTER} misses, "
                f"Skip after {EASY_SKIP_AFTER}."
                if planet_class_settings["easy"] else
                f"Easy mode off: classmates after {HELP_AFTER} misses, Skip after {SKIP_AFTER}.")
    if action == "cycles_reset":
        # A new season (or a new class) starts with nobody entered, so last
        # class's bots and ej's own test bot don't ride in its battles. Each
        # student keeps their code and best test drive, and enters again
        # with their next Test drive.
        for q in players.values():
            entry = cycles_entry(q)
            entry["points"] = entry["rounds"] = entry["wins"] = 0
            entry.update(code="", entered_at=None, ok=True, error=None,
                         kept_previous=False)
        cycles_round["number"], cycles_round["last"] = 0, None
        return ("Light Cycles season reset — everyone is back to 0 points and "
                "enters again with their next Test drive.")
    return "Unknown action."


# ---------------------------------------------------------------------------
# HTTP handling.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Pixel Pals (pixel.py): students draw a pal at /pixel, code it in the Code tab,
# then hang out together with everyone's pal on one screen. The projector is
# /pixel/show, and the teacher's overview is /pixel/teacher.
# ---------------------------------------------------------------------------
pixel_feed = []                      # the class's recent moments, for the projector
pixel_class = {"open": 0, "deep66": True, "world_dec10": True}     # missions opened for everyone; deep66: see pixel_deeper_ground; world_dec10: pixel_world_moved
pixel_write_timer = [None]

PIXEL_BADGES = {
    "first": ("🎭", "Curtain Up", "Finish your first mission"),
    "artist": ("🎨", "Pixel Artist", "Draw a pal with 2 frames or more"),
    "loop": ("🔁", "Encore!", "Use a for loop in a mission"),
    "alive": ("💓", "It's Alive!", "Bring a pal to life"),
    "move": ("💃", "Choreographer", "Code your own My Move"),
    "fives": ("🙌", "Friend to All", "High-five 5 different classmates"),
    "catcher": ("🌟", "Star Catcher", "Catch 5 stars in a row in a star shower"),
    "treasure": ("💎", "Treasure Hunter", "Find every gem in the Hang out"),
    "play_hide": ("🌿", "Hide & Seek Pal", "Finish a round of hide-and-seek"),
    "play_tag": ("🏃", "Tag Pal", "Finish a round of tag"),
    "play_race": ("🚦", "Red Light Racer", "Finish a red light, green light race"),
    "play_dance": ("🪩", "Dance Copycat", "Finish a round of copy the dance"),
    "play_code": ("💻", "Code Racer", "Finish a Code race"),
    "play_draw": ("🎨", "Picture Guesser", "Finish a game of Draw & guess"),
    "play_apples": ("🍎", "Apple Picker", "Finish a round of Apple grab"),
    "play_ball": ("⚽", "Ball Player", "Finish a round of Pal ball"),
    "play_fashion": ("👗", "Runway Star", "Finish a round of Fashion show"),
    "play_petrace": ("🐾", "Pet Racer", "Finish a Pet race"),
    "play_prop": ("🫥", "Master of Disguise", "Finish a round of Prop Hunt"),
    "angler": ("🎣", "Gone Fishing", "Catch every kind of thing in the sea"),
    "isle_friend": ("🐚", "Shell Opener", "Open a shell on your island and meet a creature"),
    "isle_gold": ("🌟", "Golden Find", "Find a golden creature on your island"),
    "isle_page": ("📖", "Page Complete", "Find every creature of one kind of home on your island"),
    "isle_book": ("🏝️", "Island Explorer", "Find every creature in the island book"),
    "isle_big": ("🗺️", "Island Builder", "Grow your island as big as it goes"),
    "isle_loved": ("💖", "Dream Island", "Get 10 hearts on your island"),
    "all": ("🏆", "Star of the Show", "Get all the stars in the game"),
    "remix": ("🎨", "Remixer", "Do a Your turn: change a mission's code your own way"),
    "fix": ("🐞", "Bug Squasher", "Do a Fix it: find and fix the bug in Pip's code"),
    "petschool": ("🎓", "Pet Teacher", "Code a trick routine for your pet in 🐾 Pets → 🎓 Pet school"),
    "bugjar": ("🫙", "Bug Collector", f"Catch {pixel_bugs.BADGE_KINDS} kinds of bug in your 🫙 Bug jar: make a mistake, then fix it"),
    "coder": ("💻", "Real Coder", f"Write {pixel.LINES_BADGE} lines of code in missions"),
    "master": ("💎", "Code Master", f"Master {pixel.MASTER_BADGE} missions: 3 stars, Your turn and Fix it"),
    "show": ("🎬", "Show Maker", "Make a show of your own on the Free stage, 5 steps or more"),
    "showtime": ("🎤", "Showtime", "Perform your Free stage show in the Hang out"),
    "arcade": ("🕹️", "Game Maker", "Post a game to the 🕹️ Arcade"),
    "mural": ("🖼️", "Mural Maker", "Paint 10 squares on the class mural"),
    "gallery": ("🏛️", "Gallery Star", "Sell a copy of your painting at the Museum"),
    "hatch": ("🐣", "Pet Pal", "Hatch your first pet"),
    "shiny": ("✨", "Lucky Shine", "Hatch a shiny pet"),
    "petcrown": ("👑", "Best Friends", "Give one pet so much love it wins a tiny crown"),
    "petbook": ("📖", "Pet Collector", "Hatch every kind of pet, the winter ones too"),
    "cardmaker": ("🗂️", "Card Maker", "Code a card about you in the Hang out: 🧢 Me, then My card"),
}


def pixel_save_soon():
    """Every computer autosaves while its student draws, so a class would
    rewrite the save file constantly. One write every few seconds covers them
    all. Called while holding `lock`."""
    def write():
        with lock:
            pixel_write_timer[0] = None
            save_state()
    if not pixel_write_timer[0]:
        pixel_write_timer[0] = threading.Timer(3, write)
        pixel_write_timer[0].daemon = True
        pixel_write_timer[0].start()


def pixel_old_level_order():
    """The mission order before 👗 Dress Up went in, for reading saves from then."""
    return [key for key in pixel.LEVEL_ORDER if key not in pixel.DRESS_KEYS and key not in pixel.PET_KEYS]


def pixel_migrate_pets():
    """🐾 Pet Tricks went in after Dress Up: the teacher's open index (a number) moves along with
    the mission it pointed at. Each save's `reached` is a mission key, so it needs nothing. Once per state file."""
    if pixel_class.get("petch"):
        return
    old = [key for key in pixel.LEVEL_ORDER if key not in pixel.PET_KEYS]
    try:
        old_open = int(pixel_class.get("open", 0))
    except (TypeError, ValueError):
        old_open = 0
    old_open = max(0, min(old_open, len(old) - 1))
    pixel_class["open"] = pixel.LEVEL_ORDER.index(old[old_open])
    pixel_class["petch"] = 1
    pixel_save_soon()


def pixel_migrate_dressup():
    """Keep every old save's open missions open after Dress Up was inserted.

    The chapter went in between My Move and Encore!, so a student who was on an
    Encore! mission must not find it behind the three new ones. Each old save's
    furthest open mission is remembered in `reached`, and the teacher's open
    index is moved along too. Runs once per state file.
    """
    if pixel_class.get("dressup"):
        return
    old = pixel_old_level_order()
    try:
        old_open = int(pixel_class.get("open", 0))
    except (TypeError, ValueError):
        old_open = 0
    old_open = max(0, min(old_open, len(old) - 1))
    # The same mission has a new index after the three inserted ones.
    pixel_class["open"] = pixel.LEVEL_ORDER.index(old[old_open])
    for q in players.values():
        entry = q.get("pixel")
        if not isinstance(entry, dict) or "reached" in entry:
            continue
        solved = entry.get("solved") or {}
        at = len(old) - 1
        for i, key in enumerate(old):
            if not (solved.get(key) or [False])[0]:
                at = i
                break
        entry["reached"] = old[max(at, old_open)]
    pixel_class["dressup"] = 1
    pixel_class["petch"] = 1        # the line above already used today's order, with the pet missions in it
    pixel_save_soon()


# Every Pixel Pals save has these. Filled in from copies, so no two saves share a list.
PIXEL_DEFAULTS = (("drawings", []), ("pal", ""), ("solved", {}), ("code", {}),
                  ("badges", []), ("runs", {}), ("misses", {}), ("last_error", ""), ("active", 0),
                  ("gifts", []), ("wear", {}), ("friends", []), ("move", None), ("found", []),
                  ("stuff", []), ("fish", {}), ("things", {}), ("remixed", []), ("guessed", []), ("fixed", []), ("free_code", ""), ("free_runs", 0), ("free_shows", []), ("performed", 0), ("perform_until", 0),
                  ("chests", {}), ("chest_count", 0), ("mywear", []), ("made", []), ("holding", None), ("presents", {}), ("present_count", 0), ("snowballs", 0),
                  ("wedding_day", ""), ("birthday_day", ""), ("birthday_crown_day", ""),
                  ("mural_day", ["", 0, False]), ("openhouse_cool", 0), ("openhouse_day", ""),
                  ("news", 0), ("reached", pixel.LEVEL_ORDER[0]),
                  ("pets", []), ("pet_out", -1), ("berries_used", 0), ("pet_ride", False), ("eggs", [{"egg": "egg", "warm": 0}]), ("daily", ["", 0]), ("collars", []),
                  ("paintings", []), ("paint_news", []), ("market_news", []), ("goals", []), ("digs", 0), ("dig_day", ["", 0]), ("ease", {}), ("book", {}), ("grasp", {}), ("title", ""), ("bricks", 0), ("power", {}), ("toy_code", {}), ("bolt", {}), ("shakes", {}), ("shake_count", 0), ("crystals", []), ("bell", ""))     # 🐾 everyone starts with one free egg
PIXEL_KEYS = frozenset(key for key, _ in PIXEL_DEFAULTS) | {"designs", "coins", "tabs_all", "earned"}


def pixel_entry(p):
    pixel_migrate_dressup()
    pixel_migrate_pets()
    park_now()
    entry = p.setdefault("pixel", {})
    if entry.keys() >= PIXEL_KEYS:     # filled in already: nearly every call, and it's called a lot
        return entry
    for key, value in PIXEL_DEFAULTS:
        if key not in entry:
            entry[key] = copy.deepcopy(value)
    if "designs" not in entry:      # 🖼️ kept drawings came later: start from the things this student drew and still has
        entry["designs"] = []
        for item in entry["made"] + entry["mywear"]:
            if not item.get("from") and not item.get("shop"):
                design_keep(entry, item)
    if "coins" not in entry:        # coins came later: pay for the stars and gems already earned
        firsts = sum(1 for key, stars in entry["solved"].items() if key in pixel.LEVEL_BY_KEY and stars[0])
        entry["coins"] = pixel.COINS_FIRST * firsts + pixel.COINS_STAR * pixel_stars(entry) + pixel.COINS_GEM * len(entry["found"])
    if "tabs_all" not in entry:     # 🔓 the step-by-step Hang out came later: anyone already let in keeps it all
        entry["tabs_all"] = lesson_work(entry) >= 3 or bool(entry.get("hang_let_in"))
    if "earned" not in entry:       # ⭐ levels came later: start from what missions paid (spent coins aren't known),
        firsts = sum(1 for key, stars in entry["solved"].items() if key in pixel.LEVEL_BY_KEY and stars[0])
        entry["earned"] = max(entry["coins"], pixel.COINS_FIRST * firsts + pixel.COINS_STAR * pixel_stars(entry))
        entry["spun"] = max(1, pixel.pal_level(entry["earned"])[0] - 1)     # and leave one spin waiting as a hello
    return entry


pixel_rush = {"until": 0}       # ⚡ the teacher's Double coins, in memory only: a restart ends it
pixel_timer = {"until": 0, "of": 0, "then": "", "n": 0}     # ⏱️ the teacher's class timer, in memory only
TIMER_THEN = ("hang", "code", "stop")      # what comes when it ends: 🎉 Hang out, 💻 coding, 🧹 pack up
TIMER_AFTER = 90                           # seconds pages still show "time's up" after it ends


def timer_view():
    t, now = pixel_timer, time.time()
    if not t["until"] or now > t["until"] + TIMER_AFTER:
        return None
    return {"left": max(0, int(t["until"] - now + .999)), "of": t["of"], "then": t["then"], "n": t["n"]}


pixel_freeze = {"on": False}     # ❄️ the teacher froze every student's screen, in memory only: a restart unfreezes


def hush_view():
    """What every student page asks every few seconds: ❄️ frozen, and 🕐 the hour in blocks."""
    day, race = bug_day_now(), symbol_race_now()      # 🐛 just enough to know when to ask /pixel/bugday; ⌨️ a race to join
    return {"freeze": pixel_freeze["on"], "blocks": bool(pixel_class.get("blocks_on")), "bug_day": [day["bid"], day["reveal"]] if day else None,
            "class_puzzle": [cp["cid"], cp["round"]] if (cp := class_puzzle_now()) else None,
            "symbol_race": [race["rid"], round((race["until"] - time.time()) * 1000), race.get("focus", ""),
                            max(0, round((race.get("focus_until", 0) - time.time()) * 1000))] if race and time.time() < race["until"] - 3 else None}


pixel_breather = {"at": 0}       # 🫧 when the teacher last pressed Class breather, in memory only
BREATHER_SECONDS = 45            # pages that ask within this long after it join in


def breather_now():
    at = pixel_breather["at"]
    return int(at) if at and time.time() - at < BREATHER_SECONDS else 0


def pixel_rush_left():
    return max(0, int(pixel_rush["until"] - time.time() + .999))


# 🙋 Who is on Pixel Pals right now, for the teacher's "Needs you now" card. In memory only.
# Every open page asks /pixel/rush every 15 s; that ask says who it is and which view is showing.
pixel_online = {}               # id -> {"seen", "since", "view", "firsts", "firsts_since"}
ONLINE_GONE = 60                # no word from a page for this long and they've gone
NEED_NO_CODE = 6 * 60           # on this long and not one run yet
NEED_NO_STAR = 10 * 60          # on this long without finishing a new mission
NEED_HAND = 60                  # ✋ this long with "Stuck? Put your hand up" on a line they have to write themselves
ONLINE_VIEWS = {"draw": "drawing", "stage": "coding", "hang": "in the Hang out", "bake": "baking"}
pixel_notes = {}                # 📣 id -> a note from the teacher, handed over with that page's next /pixel/rush ask
NOTE_KEEP = 10 * 60             # a note nobody picked up in this long is dropped
AWAY_SHOWN = 10 * 60            # 📴 a page that went quiet is listed as away for this long


def pixel_firsts(entry):
    return sum(1 for key in pixel.LEVEL_ORDER if (entry["solved"].get(key) or [False])[0])


# 📚 Lesson time: the teacher picks how many missions, and until a student has done that many
# since it was switched on, only the Code tab opens. Kept in pixel_class["lesson"], so a restart keeps it.
LESSON_MAX = 10
LESSON_MINS_MAX = 60        # ⏱️ and at most this many minutes on Code


def lesson_work(entry):
    """Coding done so far: first finishes, Your turns and Fix its."""
    return pixel_firsts(entry) + sum(k in pixel.LEVEL_BY_KEY for k in entry["remixed"]) + sum(k in pixel.LEVEL_BY_KEY for k in entry["fixed"])


def lesson_of(p):
    """What this student still has to do, {"done", "need"}, or None when nothing is locked."""
    lesson = pixel_class.get("lesson")
    if not lesson or p["id"] in lesson["let_go"]:
        return None
    entry = pixel_entry(p)
    own = entry.get("lesson_need")                 # 📚 the teacher set this student's own number (0 is none)
    if own == 0:
        return None
    base = lesson["base"].get(p["id"], 0)          # not here when it began: they had done nothing
    total = 2 * len(pixel.LEVELS) + sum(bool(lv["fix"]) for lv in pixel.LEVELS)
    need = min(lesson["need"] if own is None else own, total - base)       # nobody is asked for more than there is left to do
    done = lesson_work(entry) - base
    # ⏱️ and the minutes on Code the teacher asked for, so nobody does the missions in a rush and leaves
    secs = lesson.get("mins", 0) * 60 - lesson.get("coded", {}).get(p["id"], 0) if need > 0 else 0
    if done < need or secs > 0:
        return {"done": done, "need": need, "mins_left": max(0, -(-secs // 60))}
    return None


# 🔓 The Hang out opens bit by bit. A new student gets the first few buttons, and every
# bit more coding (first finishes, Your turns, Fix its) opens the next two, so coding
# is what makes the Hang out grow. Students who were in the Hang out before this came
# keep everything (entry["tabs_all"]), and the teacher can open it all for everyone.
HANG_TABS = {"home": 5, "pets": 5, "shop": 7, "art": 7, "make": 9, "party": 9, "island": 9}


def hang_shut(entry):
    """{pane: coding still to do} for the Hang out buttons still shut; {} when all are open."""
    if pixel_class.get("tabs_open") or entry.get("tabs_all"):
        return {}
    done = lesson_work(entry)
    return {pane: need - done for pane, need in HANG_TABS.items() if done < need}


def lesson_start(need, mins=0):
    pixel_class["lesson"] = {"need": need, "let_go": [], "mins": mins, "coded": {},
                             "base": {q["id"]: lesson_work(pixel_entry(q)) for q in players.values() if q.get("pixel")}}
    for pid in list(pixel_room["here"]):
        if pid in players and lesson_of(players[pid]):
            room_leave(pid)
    game_tick(time.time())
    room_event("lesson", loc=None)


# ---- 🪄 Magic, 🏷️ titles and the 🎡 Fun Park (pixel_magic.py): all won only by coding ----------------
def magic_won(entry):
    """{chapter: 1 for its magic, 2 for SUPER} for every chapter this student has finished."""
    out = {}
    for i, ch in enumerate(pixel.CHAPTERS):
        keys = [lv["key"] for lv in pixel.LEVELS if lv["chapter"] == i]
        if all((entry["solved"].get(k) or [False])[0] for k in keys):
            out[ch["key"]] = 2 if all(pixel_mastered(entry, k) for k in keys) else 1
    return out


def magic_titles(entry):
    won = magic_won(entry)
    titles = {ch: pixel_magic.SPELLS[ch]["title"] for ch in won}
    if len(won) == len(pixel.CHAPTERS):
        titles["all"] = pixel_magic.ALL_TITLE
    return titles


def belt_view(entry):
    """🥋 {"have": how many belts (0 = none yet), "next": what the next one still needs, or None}."""
    by_ch = {}
    for lv in pixel.LEVELS:
        by_ch.setdefault(pixel.CHAPTERS[lv["chapter"]]["key"], []).append(lv["key"])
    have = 0
    for belt in pixel.BELTS:
        left = sum(1 for ch in belt["chapters"] for k in by_ch[ch] if not (entry["solved"].get(k) or [False])[0])
        gems = [ch for ch in belt["chapters"] if not any(pixel_mastered(entry, k) for k in by_ch[ch])]
        if left or gems:
            return {"have": have, "next": {"missions": left, "gems": gems}}
        have += 1
    return {"have": have, "next": None}


def belt_icon(entry):
    have = belt_view(entry)["have"]
    return pixel.BELTS[have - 1]["icon"] if have else ""


def title_of(entry):
    return magic_titles(entry).get(entry["title"], "")


def magic_view(entry):
    won = magic_won(entry)
    if not entry.get("magic_hello") and not won:
        entry["magic_hello"] = True       # nothing to show: everything from now on gets its own card
    return {"on": not pixel_class.get("magic_off"), "spells": pixel_magic.SPELLS, "won": won, "title": entry["title"], "titles": magic_titles(entry),
            "all_title": pixel_magic.ALL_TITLE, "hello": not entry.get("magic_hello")}


def room_magic(p, spot, key):
    """One go of a chapter's magic, seen by everyone who's in the same place."""
    if pixel_class.get("magic_off"):
        return {"error": "Magic is resting today."}
    level = magic_won(pixel_entry(p)).get(key, 0) if isinstance(key, str) else 0
    if not level:
        return {"error": "Finish that chapter first to win its magic."}
    now = time.time()
    left = spot.get("magic_until", 0) - now
    if left > 0 and not no_wait(p):
        return {"error": f"🪄 Your magic is ready again in {math.ceil(left)} seconds.", "wait": math.ceil(left)}
    if spot.get("prop"):
        return {"error": "Turn off Be a prop first."}
    if (spot["rest"] or "").startswith("ride:"):
        return {"error": "Get off the ride first. Click the ground!"}
    ms = round(pixel_magic.SPELLS[key]["ms"] * (pixel_magic.SUPER_MORE if level == 2 else 1))
    spot["magic_until"] = now + ms / 1000 + pixel_magic.GAP
    room_event("magic", seat=spot["seat"], key=key, big=level == 2, ms=ms, seed=random.randrange(1000))
    return {"ok": True, "wait": 0 if no_wait(p) else math.ceil(ms / 1000 + pixel_magic.GAP)}


def room_title(p, spot, key):
    """🏷️ The title on the name tag: one that's won, or "" for none. Works outside the Hang out too."""
    entry = pixel_entry(p)
    if key and (not isinstance(key, str) or key not in magic_titles(entry)):
        return {"error": "Finish that chapter first to win its title."}
    entry["title"] = key or ""
    pixel_save_soon()
    if spot:
        spot["title"] = title_of(entry)
        room_event("title", seat=spot["seat"], title="" if spot.get("hid") else spot["title"])
    return {"ok": True, "title": entry["title"]}


# 🗂️ My card: after the Pet card mission, a student codes a card about themselves, like
#   me = {"food": "pizza", "pet": "cat"}
# and a friend who high-fives them sees it. Short, filtered facts, like a typed name.
CARD_FACTS = 5
CARD_SHOW_GAP = 4          # seconds between two Show my cards
CARD_START = 'me = {"food": "pizza", "colour": "blue"}'


def card_open(entry):
    return bool(entry["solved"].get("f1", [False])[0])


def card_from_code(code):
    """The facts on the card  me  in some code: ([[name, value], ...], None) or (None, what's wrong)."""
    if not isinstance(code, str) or len(code) > 600:
        return None, "That's too much code for a card."
    out = pixel.perform(code)
    if out["error"]:
        return None, out["error"]
    me = out["report"].values.get("me")
    if not isinstance(me, dict):
        return None, 'Make a card called  me  , like  me = {"food": "pizza"}'
    if not me:
        return None, 'Put a fact on your card, like  me = {"food": "pizza"}'
    if len(me) > CARD_FACTS:
        return None, f"A card shows {CARD_FACTS} facts at most. Take some off."
    facts = []
    for key, value in me.items():
        name, said = pixel.made_name(str(key)), pixel.made_name(pixel.show_value(value))
        if not name or not said:
            return None, 'Use letters and numbers on your card, like  "food": "pizza"'
        if not pixel.made_name_ok(name) or not pixel.made_name_ok(said):
            return None, f'Pick other words for "{name}". Your card is for the whole class to see.'
        facts.append([name, said])
    return facts, None


def room_card(p, spot, code):
    """🗂️ Save a student's card from their code. Works outside the Hang out too."""
    entry = pixel_entry(p)
    if not card_open(entry):
        return {"error": "Finish the 🗂️ Pet card mission first."}
    facts, wrong = card_from_code(code)
    if wrong:
        return {"error": wrong}
    entry["card"], entry["card_code"] = facts, code.strip()
    earned = []
    pixel_badge(p, "cardmaker", earned)
    pixel_save_soon()
    if spot:
        spot["card"] = facts
        room_event("card", seat=spot["seat"], card=facts)
    return {"ok": True, "card": facts, "badges": earned}


def park_now():
    """The class's Fun Park: {"bricks", "by": {ride: [who helped, in order]}}. Made the first time it's
    asked for; the place went in before the Snow Village, so drawings left there move along with it."""
    if "park" not in pixel_class:
        pixel_class["park"] = {"bricks": 0, "by": {}}
        if winter():
            edge = hang_places().index(pixel_magic.PARK) * pixel.PLACE_W
            for row in pixel_class.get("placed", []):
                if row["x"] >= edge:
                    row["x"] += pixel.PLACE_W
    return pixel_class["park"]


def park_view(p=None):
    park = park_now()
    done, have, need = pixel_magic.stage(park["bricks"])
    names = lambda key: [hang_name(players[pid]) for pid in park["by"].get(key, []) if pid in players and not pixel_entry(players[pid]).get("hide_name")]
    built, build = pixel_magic.BUILDS[:done], pixel_magic.BUILDS[done] if need else None
    out = {"open": [key for key in pixel_magic.RIDE_ORDER if key in built], "gold": [key for key in pixel_magic.RIDE_ORDER if pixel_magic.GOLD + key in built],
           "have": have, "need": need, "next": build and build.replace(pixel_magic.GOLD, ""), "name": build and pixel_magic.build_name(build),
           "rides": pixel_magic.RIDES, "by": {key: names(key) for key in pixel_magic.BUILDS[:done + 1]}}
    return dict(out, mine=pixel_entry(p)["bricks"]) if p else out


def park_brick(p, n):
    """🧱 Puts this student's bricks in. Returns the ride that opened, if one did."""
    park = park_now()
    opened = None
    for _ in range(n):
        done = pixel_magic.stage(park["bricks"])[0]
        if done == len(pixel_magic.BUILDS):
            break
        by = park["by"].setdefault(pixel_magic.BUILDS[done], [])
        if p["id"] not in by:
            by.append(p["id"])
        park["bricks"] += 1
        pixel_entry(p)["bricks"] += 1
        if pixel_magic.stage(park["bricks"])[0] > done:
            opened = pixel_magic.BUILDS[done]
            icon, name = pixel_magic.RIDES[opened.replace(pixel_magic.GOLD, "")]["icon"], pixel_magic.build_name(opened)
            pixel_feed_add(f"{icon} The class built the {name}!")
            room_event("parkopen", loc=None, ride=opened, icon=icon, name=name, gold=opened.startswith(pixel_magic.GOLD), moment=True)
    room_event("brick", loc=None, by=hang_name(p))
    return opened


def room_ride(p, spot, key):
    """🎢 Onto a ride the class has built, or 🎆 the fireworks go off."""
    park = park_view()
    if spot["loc"] or not isinstance(key, str) or key not in pixel_magic.RIDES:
        return {"error": "bad"}
    if pixel_class.get("magic_off"):
        return {"error": "The rides are resting today."}
    if key not in park["open"]:
        return {"error": f"The {pixel_magic.RIDES[key]['name']} isn't built yet. Every mission adds a 🧱 brick!"}
    if spot.get("prop"):
        return {"error": "Turn off Be a prop first."}
    ride, left, now = pixel_magic.RIDES[key], hang_places().index(pixel_magic.PARK) * pixel.PLACE_W, time.time()
    if key == "fireworks":
        if now - pixel_room.get("fireworks", 0) < pixel_magic.FIREWORKS_GAP and not no_wait(p):
            return {"error": "🎆 The fireworks are loading. Try again soon!"}
        pixel_room["fireworks"] = now
        room_event("fireworks", loc=0, x=left, by=spot["name"], seed=random.randrange(1000))
        return {"ok": True}
    rest = "ride:" + key
    if spot["rest"] != rest and sum(s["rest"] == rest for s in pixel_room["here"].values()) >= ride["seats"]:
        return {"error": f"The {ride['name']} is full. Wait for a friend to get off!"}
    spot.update(x=left + ride["x"], y=ride["deep"], rest=rest)
    spot.pop("bite", None)
    room_event("rest", seat=spot["seat"], name=rest, x=spot["x"], y=spot["y"])
    return {"ok": True}


# ---- 🔋 Pal power: the Hang out runs on a battery that only coding charges -------------------------
# It runs down only while the pal is in the Hang out, and a new day starts full. An empty one makes the
# pal sleepy: it can still walk, sit, talk and visit. It's kept on the student's record, so a reload,
# another laptop or leaving and coming back never fills it.
POWER_TICK = 30            # the most seconds one look at the clock can take, so a server pause costs nobody
POWER_GRACE = {"make": 900, "paint": 900, "sew": 900, "design": 900, "mural": 60}     # a drawing in progress can be finished
POWER_STOPS = {"fx", "fish", "dig", "snowball", "ornament", "mural", "paint", "market", "buy", "mystery", "furnish",
               "unfurnish", "look", "style", "place", "unplace", "poke", "mymove", "perform", "wear", "sew", "unsew", "make",
               "make_again", "eat", "hold", "unmake", "pet", "toss", "prop", "toy", "wedding", "openhouse", "give", "magic", "ride"}
POWER_WORDS = "😴 Your pal is sleepy. Code something to wake it up!"


def power_full():
    """How many seconds a full battery lasts, or 0 when the teacher has Pal power off."""
    return pixel_power.SPEEDS.get(pixel_class.get("power", "off"), 0)


def power_mine(entry):
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    mine = entry["power"]
    if mine.get("day") != today:
        mine.clear()
        mine.update(day=today, left=1.0, coded=0, shapes={}, seen=[], misses=0, empty_at=0)
    return mine


def power_bars(mine):
    return min(pixel_power.BARS, math.ceil(mine["left"] * pixel_power.BARS - 1e-9))


def power_touch(p, now=None):
    """Takes off the time this pal has been in the Hang out since the last look."""
    now = time.time() if now is None else now
    mine, spot, full = power_mine(pixel_entry(p)), pixel_room["here"].get(p["id"]), power_full()
    if not spot:
        return mine
    gone = max(0, min(POWER_TICK, now - spot.get("power_at", now)))
    spot["power_at"] = now
    if full and pixel_room["open"] and gone:
        was = power_bars(mine)
        mine["left"] = max(0.0, mine["left"] - gone / full)
        if not mine["left"] and was:
            mine["empty_at"] = now
        if power_bars(mine) != was:
            pixel_save_soon()
    sleepy = bool(full and not mine["left"])
    if sleepy != bool(spot.get("sleepy")):
        spot["sleepy"] = sleepy
        room_event("sleepy", seat=spot["seat"], on=sleepy)
    return mine


def power_view(p):
    if not power_full():
        return None
    mine = power_touch(p)
    return {"bars": power_bars(mine), "sleepy": not mine["left"]}


def power_charge(p, kind):
    """Coding charges the battery. Returns the bars there are now, or None with Pal power off."""
    mine = power_touch(p)
    mine["coded"] += 1
    mine["left"] = min(1.0, mine["left"] + pixel_power.CHARGE[kind])
    mine["empty_at"] = 0
    power_touch(p)
    pixel_save_soon()
    return power_bars(mine) if power_full() else None


def power_stops(p, spot, what, data):
    """Whether a sleepy pal has to code before it can do this. Walking, sitting, talking, visiting,
    high-fives and a game, show or wedding that's already going are never stopped."""
    if not power_full():
        return False
    mine = power_touch(p)
    if mine["left"]:
        return False
    game = pixel_room.get("game")
    if game and spot["seat"] in game["joined"] and game["phase"] in ("hiding", "playing", "dressing", "runway"):
        return False
    if what == "game":
        kind = data.get("kind") if data.get("action") == "create" else (game or {}).get("kind")
        return data.get("action") in ("create", "join") and kind != "code"
    if what == "openhouse" and data.get("action") not in ("start", None):
        return False
    if what == "move":
        return data.get("name") != "wave"
    if data.get("action") in ("undo", "list", "seen"):       # looking, and taking your own square back
        return False
    if what not in POWER_STOPS or what == "pet" and data.get("do") in ("feed", "school"):       # coding a pet charges it, so it works sleepy
        return False
    return time.time() - mine["empty_at"] > POWER_GRACE.get(what, 0)


# ---- 🔧 Tinker tags: change a toy's code, and everyone gets your version for a few minutes ----------
def tinkers_now():
    now = time.time()
    for key in [k for k, t in pixel_room["tinkers"].items() if t["until"] <= now]:
        del pixel_room["tinkers"][key]
    return pixel_room["tinkers"]


def tinkers_view():
    return [{"place": place, "name": name, "by": hang_name(players[t["pid"]]), "of": t["of"]}
            for (place, name), t in tinkers_now().items() if t["pid"] in players]


def toy_powers(entry):
    """⚡ The chapter powers this student can use in toy code (their chapter is finished), and which are done."""
    won, done = magic_won(entry), entry.get("toy_powers", [])
    return [{"ch": ch, "icon": icon, "name": name, "ask": ask, "done": ch in done}
            for ch, icon, name, ask, _check in pixel_power.POWERS if ch in won]


def toy_power_won(p, entry, toy, code):
    """⚡ The first power this toy code shows that wasn't done before: kept, paid, and said. Or None."""
    open_ = [x for x in toy_powers(entry) if not x["done"]]
    if not open_:
        return None
    report, checks = pixel_power.report(toy, code), {ch: check for ch, *_rest, check in pixel_power.POWERS}
    got = next((x for x in open_ if checks[x["ch"]](report, toy)), None)
    if got:
        entry.setdefault("toy_powers", []).append(got["ch"])
        pixel_feed_add(f"⚡ {hang_name(p)} used {got['icon']} {got['name']} in a Hang out toy!")
        got = dict(got, done=True, coins=pixel_pay(p, pixel_power.POWER_COINS, play=False))
    return got


def room_tinker(p, spot, data):
    """Opens a toy's code ("look"), or runs a student's version of it for everyone."""
    toy, place, code, now = data.get("toy"), data.get("place"), data.get("code"), time.time()
    if toy not in pixel.HANG_TOYS or not isinstance(place, str) or place not in hang_places() or spot["loc"]:
        return {"error": "bad"}
    entry = pixel_entry(p)
    mine, lv = power_mine(entry), pixel_power.level(entry["solved"])
    if code is None:
        return {"ok": True, "code": entry["toy_code"].get(toy) or pixel_power.starter(toy, lv), "loops": lv,
                "chips": [f"{pixel_power.own(toy)}()", *pixel_power.CHIPS], "powers": toy_powers(entry)}
    if not isinstance(code, str) or len(code) > pixel_power.CODE_MAX:
        return {"error": "That code is too long for a toy."}
    if now - spot.get("tinkered", 0) < pixel_power.TINKER_GAP:
        return {"error": "One moment..."}
    spot["tinkered"] = now
    steps, error = pixel_power.run(toy, code)
    steps, hushed = pixel_power.steps_for(steps, pixel_room["words"])

    def miss(message, **more):
        mine["misses"] += 1
        show = mine["misses"] >= pixel_power.ANSWER_AFTER
        return dict(more, ok=True, message=message, answer=pixel_power.answer(mine, toy, lv) if show else None)

    if error:
        return miss("🐞 " + error, ran=False)
    if not steps:
        return miss("Only words from 💬 Say can show. Try  say(\"Wow!\")" if hushed else f"Nothing happens yet. Add  {pixel_power.own(toy)}()", ran=False)
    entry["toy_code"][toy] = code
    pixel_room["tinkers"][(place, toy)] = {"pid": p["id"], "steps": steps, "until": now + pixel_power.TINKER_FOR, "of": TOY_WORDS[toy]}
    room_toy(spot, toy, steps)
    pixel_save_soon()
    power = toy_power_won(p, entry, toy, code)                 # ⚡ a chapter's idea in a toy
    said = f"⚡ {power['icon']} {power['name']}! +{power['coins']} 🪙 " if power else ""
    why = pixel_power.charges(mine, toy, code)
    if why:
        return miss(f"{said}It works! {why}", ran=True, charged=False, power=power, powers=toy_powers(entry))
    mine["misses"] = 0
    pixel_power.keep(mine, toy, code)
    bars = power_charge(p, "tinker")
    coins = pixel_pay(p, TINKER_COINS, play=False) if mine["coded"] <= TINKER_PAID else 0
    return {"ok": True, "ran": True, "charged": True, "bars": bars, "coins": coins, "power": power, "powers": toy_powers(entry),
            "message": said + f"⭐ It's your {TOY_WORDS[toy]} now! Everyone gets your version." + (f" +{coins} 🪙" if coins else "")
                       + (" Some words are hidden: only words from 💬 Say can show." if hushed else "")}


# ---- 🤖 Bolt, the lost robot, and 🤝 secret handshakes (pixel_bolt.py) ----------------------------
def bolt_day():
    return time.localtime(time.time()).tm_yday + time.localtime(time.time()).tm_year * 366


def bolt_mine(entry):
    """This student's Bolt. Each day it's lost again, until they find it."""
    mine = entry["bolt"]
    if mine.get("day") != bolt_day():
        mine.update(day=bolt_day(), found=False, xp=mine.get("xp", 0), code=mine.get("code", ""))
    return mine


def bolt_row(entry):
    mine = bolt_mine(entry)
    if pixel_class.get("bolt_off"):
        return None
    return {"stage": pixel_bolt.stage(mine["xp"])} if mine["found"] else None


def bolt_view(entry):
    """Where this student's Bolt is hiding today, or that it's been found. None while the teacher has it off."""
    if pixel_class.get("bolt_off"):
        return None
    mine = bolt_mine(entry)
    at = pixel_bolt.stage(mine["xp"])
    out = {"stage": at, "found": mine["found"], "xp": mine["xp"], "next": pixel_bolt.STAGES[at + 1] if at + 1 < len(pixel_bolt.STAGES) else None,
           "name": pixel_bolt.STAGES[at][1], "from": pixel_bolt.STAGES[at][0]}
    if not mine["found"]:
        places = hang_places()
        place = pixel_bolt.lost_place(bolt_day(), places)
        x, y = pixel_bolt.SPOTS[place]
        out["lost"] = {"place": place, "x": places.index(place) * pixel.PLACE_W + x, "y": y}
    return out


def code_miss(mine, message, answer, **more):
    """A go that didn't charge: after a few, an answer to follow comes with it."""
    mine["misses"] += 1
    return dict(more, ok=True, message=message, answer=answer() if mine["misses"] >= pixel_power.ANSWER_AFTER else None)


def code_charged(p, mine, kind, code, charge="tinker"):
    """New code: it charges the battery, and pays a few coins for the first ones each day. (bars, coins)"""
    mine["misses"] = 0
    pixel_power.keep(mine, kind, code)
    bars = power_charge(p, charge)
    return bars, pixel_pay(p, TINKER_COINS, play=False) if mine["coded"] <= TINKER_PAID else 0


def room_bolt(p, spot, data):
    """find: this student's lost Bolt. poke: click one to see its code. look: open your own Bolt's code. Or code for it."""
    entry, do, code, now = pixel_entry(p), data.get("do"), data.get("code"), time.time()
    bolt = bolt_mine(entry)
    if pixel_class.get("bolt_off"):
        return {"error": "Bolt is resting today."}
    if do == "find":
        if bolt["found"] or spot["loc"]:
            return {"error": "bad"}
        lost = bolt_view(entry)["lost"]
        bolt["found"] = True
        spot["x"], spot["y"], spot["rest"] = max(8, lost["x"] - 26), lost["y"], None
        spot["bolt"] = bolt_row(entry)
        coins = pixel_pay(p, pixel_bolt.FOUND_COINS)
        room_event("bolt", seat=spot["seat"], bolt=spot["bolt"], found=True, x=spot["x"], y=spot["y"])
        pixel_save_soon()
        return {"ok": True, "coins": coins, "view": bolt_view(entry)}
    if do == "poke":
        found = next(((pid, s) for pid, s in pixel_room["here"].items() if s["seat"] == data.get("seat")), None)
        if not found or not found[1].get("bolt") or found[1]["loc"] != spot["loc"] or found[0] not in players:
            return {"error": "bad"}
        if now - found[1].get("bolted", 0) < pixel_bolt.POKE_GAP and not no_wait(p):
            return {"error": "wait"}
        found[1]["bolted"] = now
        theirs = bolt_mine(pixel_entry(players[found[0]]))
        steps, _ = pixel_bolt.run(theirs["code"] or pixel_bolt.starter(0), theirs["xp"])
        room_event("bolt", seat=found[1]["seat"], bolt=found[1]["bolt"], steps=pixel_power.steps_for(steps, pixel_room["words"])[0])
        return {"ok": True}
    if not bolt["found"]:
        return {"error": "bad"}
    mine, lv = power_mine(entry), pixel_power.level(entry["solved"])
    if code is None:
        return {"ok": True, "code": bolt["code"] or pixel_bolt.starter(lv), "loops": lv, "chips": pixel_bolt.chips(bolt["xp"])}
    if not isinstance(code, str) or len(code) > pixel_power.CODE_MAX:
        return {"error": "That code is too long for Bolt."}
    if pixel_bolt.MARK in code:
        return {"error": "Bolt can't read that."}
    if now - spot.get("tinkered", 0) < pixel_power.TINKER_GAP:
        return {"error": "One moment..."}
    spot["tinkered"] = now
    steps, error = pixel_bolt.run(code, bolt["xp"])
    steps, hushed = pixel_power.steps_for(steps, pixel_room["words"])

    def answer():
        return pixel_power.answer(mine, "bolt", lv, "beep()")
    if error:
        return code_miss(mine, "🐞 " + error, answer, ran=False)
    if not steps:
        return code_miss(mine, "Only words from 💬 Say can show. Try  say(\"Hello!\")" if hushed else "Nothing happens yet. Add  beep()", answer, ran=False)
    bolt["code"], spot["bolted"] = code, now
    was = pixel_bolt.stage(bolt["xp"])
    why = "Change a number or a word, or add a line." if pixel_power.same(code, "bolt") in (pixel_power.same(pixel_bolt.starter(n), "bolt") for n in (0, 1)) \
        else pixel_power.charges(mine, "bolt", code)
    if not why:
        bolt["xp"] += 1
    spot["bolt"] = bolt_row(entry)
    room_event("bolt", seat=spot["seat"], bolt=spot["bolt"], steps=steps, grew=spot["bolt"]["stage"] > was)
    pixel_save_soon()
    if why:
        return code_miss(mine, f"Bolt did it! {why}", answer, ran=True, charged=False)
    bars, coins = code_charged(p, mine, "bolt", code)
    view = bolt_view(entry)
    if view["stage"] > was:
        pixel_feed_add(f"🤖 {hang_name(p)}'s robot grew into {view['name']}!")
    return {"ok": True, "ran": True, "charged": True, "bars": bars, "coins": coins, "view": view, "grew": view["stage"] > was,
            "power": pixel_bolt.STAGES[view["stage"]][2], "chips": pixel_bolt.chips(bolt["xp"]),
            "message": "⭐ Bolt learned it!" + (f" +{coins} 🪙" if coins else "")
                       + (" Some words are hidden: only words from 💬 Say can show." if hushed else "")}


# ---- 🪨 The cave door --------------------------------------------------------------------------------
def cave_left():
    """Where the Crystal cave starts in the world, or None while it's shut."""
    places = hang_places()
    return places.index(pixel_bolt.CAVE) * pixel.PLACE_W if pixel_bolt.CAVE in places else None


def cave_view(p=None):
    """The three stones, as everyone sees them, and this week's crystal. None while the teacher has it off."""
    if pixel_class.get("bolt_off"):
        return None
    cave, week = pixel_room["cave"], pixel_bolt.cave_week(bolt_day())
    out = {"open": cave["open"], "lit": [row and row["name"] for row in cave["lit"]], "crystal": week % len(pixel_bolt.CRYSTALS),
           "name": pixel_bolt.CRYSTALS[week % len(pixel_bolt.CRYSTALS)], "week": week}
    if p:
        out["have"] = week in pixel_entry(p)["crystals"]
    return out


def cave_wait(p):
    """Why this student has to leave the next stone to a friend, or "". Once everyone here has lit one, anyone can."""
    lit = {row["pid"] for row in pixel_room["cave"]["lit"] if row}
    if p["id"] in lit and not no_wait(p) and not set(pixel_room["here"]) <= lit:
        return "You lit a stone! Now ask a friend to light the next one. 🤝"
    return ""


def room_cave(p, spot, data):
    """look: the stones. A stone with code: try to light it. go: walk in. note: a crystal sings. crystal: touch this week's."""
    if pixel_class.get("bolt_off"):
        return {"error": "The cave is resting today."}
    do, cave, now, entry = data.get("do"), pixel_room["cave"], time.time(), pixel_entry(p)
    if spot["loc"]:
        return {"error": "Go out the door first!"}
    if do in ("go", "note", "crystal"):
        left = cave_left()
        if left is None:
            return {"error": "The cave is shut. Light all 3 stones!"}
        if do == "go":
            spot["x"], spot["y"] = room_free_spot(left, left + pixel.PLACE_W, spot)
            spot["rest"] = None
            spot.pop("bite", None)
            room_event("go", seat=spot["seat"], x=spot["x"], y=spot["y"])
            return {"ok": True}
        if not left <= spot["x"] < left + pixel.PLACE_W:
            return {"error": "Walk into the cave first!"}
        if do == "note":
            n = data.get("n")
            if type(n) is not int or not 0 <= n < len(pixel_bolt.CAVE_NOTES):
                return {"error": "bad"}
            room_event("cavenote", seat=spot["seat"], crystal=n)
            return {"ok": True}
        view = cave_view(p)
        if view["have"]:
            return {"ok": True, "have": True, "message": f"💎 You have this week's {view['name']}. A new one comes next week!"}
        entry["crystals"].append(view["week"])
        coins = pixel_pay(p, pixel_bolt.CRYSTAL_COINS)
        room_event("cavecrystal", seat=spot["seat"])
        pixel_save_soon()
        return {"ok": True, "coins": coins, "message": f"💎 You got the {view['name']}! That's {len(entry['crystals'])}. +{coins} 🪙"}
    jobs = [pixel_bolt.cave_job(bolt_day(), cave["opened"], i) for i in range(pixel_bolt.CAVE_STONES)]
    n, code = data.get("stone"), data.get("code")
    if n is None:
        return {"ok": True, "open": cave["open"], "wait": cave_wait(p),
                "stones": [{"icons": pixel.race_icons(job["want"], job.get("notes")), "job": job["job"], "by": row and row["name"]}
                           for job, row in zip(jobs, cave["lit"])]}
    if type(n) is not int or not 0 <= n < len(jobs):
        return {"error": "bad"}
    if cave["open"]:
        return {"error": "The cave is open! Walk in."}
    if cave["lit"][n]:
        return {"error": f"{cave['lit'][n]['name']} lit this stone already. Try another one!"}
    if cave_wait(p):
        return {"error": cave_wait(p)}
    job, mine = jobs[n], power_mine(entry)
    if code is None:
        return {"ok": True, "code": "", "loops": job.get("loops", 0), "chips": pixel.chest_chips(job), "name": job["job"],
                "icons": pixel.race_icons(job["want"], job.get("notes"))}
    if not isinstance(code, str) or len(code) > CODE_MAX:
        return {"error": "That code is too long for a stone."}
    if now - spot.get("tinkered", 0) < CODE_RUN_GAP:
        return {"error": "One moment..."}
    spot["tinkered"] = now
    out = pixel.race_check(job, code, "The stone wants")
    if not out["ok"]:
        return code_miss(mine, out["message"], lambda: job["answer"], ran=False)
    mine["misses"] = 0
    cave["lit"][n] = {"pid": p["id"], "name": spot["name"]}
    coins = pixel_pay(p, pixel_bolt.CAVE_COINS, play=False)
    bars = power_charge(p, "code")
    code_spotlight(spot, job, out["steps"], now, "🪨 Lit a stone!", False)
    done = all(cave["lit"])
    if done:
        cave.update(open=True, opened=cave["opened"] + 1)
        names = list(dict.fromkeys(row["name"] for row in cave["lit"]))
        pixel_feed_add(f"🪨 {' and '.join([', '.join(names[:-1])] * bool(names[:-1]) + names[-1:])} coded the cave door open!")
    room_event("cave", loc=None, by=spot["name"], lit=sum(map(bool, cave["lit"])), open=done, moment=True)
    pixel_save_soon()
    return {"ok": True, "ran": True, "charged": True, "bars": bars, "coins": coins, "done": done,
            "message": f"🪨 You lit a stone! +{coins} 🪙" + (" The cave is open!" if done else "")}


# ---- 🔔 Doorbells --------------------------------------------------------------------------------------
def bell_rings(p, host, home):
    """A friend came in: the door does its student's code, and the student hears about it wherever they are.
    Returns what the door does, for the friend: their screen starts again at home, after this event."""
    if pixel_class.get("bolt_off"):
        return None
    code, now, owner = pixel_entry(host)["bell"], time.time(), pixel_room["here"].get(host["id"])
    if owner:
        room_event("rang", seat=owner["seat"], by=hang_name(p), coded=bool(code))
    if code and now - home.get("rang", 0) >= pixel_bolt.BELL_GAP:
        home["rang"] = now
        return bell_play(home, code)
    return None


def bell_play(home, code):
    steps = pixel_power.steps_for(pixel_bolt.bell_run(code)[0], pixel_room["words"])[0]
    bell = {"x": room_left(home, 0) + 34, "steps": steps}
    room_event("bell", loc=home["id"], **bell)
    return bell


def room_bell(p, spot, data):
    """Opens a student's doorbell code, or saves it and plays it."""
    if pixel_class.get("bolt_off"):
        return {"error": "Doorbells are resting today."}
    entry, code, now = pixel_entry(p), data.get("code"), time.time()
    mine, lv, home = power_mine(entry), pixel_power.level(entry["solved"]), home_of(entry)
    if spot["loc"] != home["id"]:
        return {"error": "Go to your own home to code its doorbell."}
    if code is None:
        return {"ok": True, "code": entry["bell"] or pixel_bolt.BELL_STARTER, "loops": lv, "chips": list(pixel_bolt.BELL_CHIPS)}
    if not isinstance(code, str) or len(code) > pixel_power.CODE_MAX:
        return {"error": "That code is too long for a doorbell."}
    if pixel_bolt.MARK in code:
        return {"error": "A doorbell can't read that."}
    if now - spot.get("tinkered", 0) < pixel_power.TINKER_GAP:
        return {"error": "One moment..."}
    spot["tinkered"] = now
    steps, error = pixel_bolt.bell_run(code)
    steps, hushed = pixel_power.steps_for(steps, pixel_room["words"])

    def answer():
        return pixel_power.answer(mine, "bell", lv, "ring()", pixel_bolt.BELL_CHIPS[1:])
    if error:
        return code_miss(mine, "🐞 " + error, answer, ran=False)
    if not steps:
        return code_miss(mine, "Only words from 💬 Say can show. Try  say(\"Hello!\")" if hushed else "Nothing happens yet. Add  ring()", answer, ran=False)
    entry["bell"] = code
    bell_play(home, code)
    pixel_save_soon()
    why = "Change a word, or add a line." if pixel_power.same(code, "bell") == pixel_power.same(pixel_bolt.BELL_STARTER, "bell") else pixel_power.charges(mine, "bell", code)
    if why:
        return code_miss(mine, f"It works! {why}", answer, ran=True, charged=False)
    bars, coins = code_charged(p, mine, "bell", code)
    return {"ok": True, "ran": True, "charged": True, "bars": bars, "coins": coins,
            "message": "🔔 That's your doorbell now!" + (f" +{coins} 🪙" if coins else "")
                       + (" Some words are hidden: only words from 💬 Say can show." if hushed else "")}


def shake_steps(p, other_id):
    """This student's half of the handshake with that friend, or None."""
    code = pixel_entry(p)["shakes"].get(other_id)
    if not code:
        return None
    return pixel_power.steps_for(pixel_bolt.shake_run(code)[0], pixel_room["words"])[0][:pixel_bolt.SHAKE_STEPS] or None


def shake_of(a, b):
    """Both halves of the handshake two students have. A half that isn't there yet is None."""
    return shake_steps(a, b["id"]), shake_steps(b, a["id"])


# ---- 🚂 The Code train: friends hop on, and each one gets a car of their own behind the engine ----
TRAIN_RIDE = "codetrain"
TRAIN_CARS = 4          # the most friends one train pulls


def train_riders(spot):
    """The pals riding in the cars behind this pal's train."""
    rest = f"train:{spot['seat']}"
    return [s for s in pixel_room["here"].values() if s["rest"] == rest]


def train_drop(spot):
    """The train stops being a train (its driver left, went home or put on another ride): everyone gets off."""
    for s in train_riders(spot):
        s["rest"] = None
        room_event("walk", seat=s["seat"], x=s["x"], y=s["y"])


def room_hop(spot, data):
    """🚂 Hops into a new car at the back of a friend's Code train."""
    driver = next((s for s in pixel_room["here"].values() if s["seat"] == data.get("seat") and s is not spot), None)
    if not driver or driver["loc"] != spot["loc"]:
        return {"error": "Your friend isn't here right now."}
    if (driver["wear"] or {}).get("ride") != TRAIN_RIDE or driver["rest"] or driver.get("prop"):
        return {"error": f"{driver['name']} isn't driving the Code train right now."}
    if spot.get("prop"):
        return {"error": "Turn off Be a prop first."}
    rest = f"train:{driver['seat']}"
    if spot["rest"] != rest and len(train_riders(driver)) >= TRAIN_CARS:
        return {"error": f"{driver['name']}'s train is full. Wait for a friend to get off!"}
    train_drop(spot)       # your own train's riders get off first
    spot.update(x=driver["x"], y=driver["y"], rest=rest)
    spot.pop("bite", None)
    room_event("rest", seat=spot["seat"], name=rest, x=spot["x"], y=spot["y"])
    return {"ok": True}


def room_shake(p, spot, data):
    """Opens your half of the secret handshake with a friend, or saves a new one."""
    code, now = data.get("code"), time.time()
    found = next(((pid, s) for pid, s in pixel_room["here"].items() if s["seat"] == data.get("seat")), None)
    if pixel_class.get("bolt_off"):
        return {"error": "Handshakes are resting today."}
    if not found or found[1] is spot or found[0] not in players:
        return {"error": "Your friend has left the Hang out."}
    other, q = found[1], players[found[0]]
    entry, theirs, name = pixel_entry(p), pixel_entry(q), other["name"]
    if name not in entry["friends"]:
        return {"error": f"High-five {name} first!"}
    mine, lv = power_mine(entry), pixel_power.level(entry["solved"])
    if code is None:
        return {"ok": True, "code": entry["shakes"].get(q["id"]) or pixel_bolt.SHAKE_STARTER, "loops": lv, "chips": list(pixel_bolt.SHAKE_CHIPS),
                "name": name, "theirs": theirs["shakes"].get(p["id"]) if shake_steps(q, p["id"]) else None, "mine": q["id"] in entry["shakes"]}
    if not isinstance(code, str) or len(code) > pixel_power.CODE_MAX:
        return {"error": "That code is too long for a handshake."}
    if now - spot.get("tinkered", 0) < pixel_power.TINKER_GAP:
        return {"error": "One moment..."}
    spot["tinkered"] = now
    steps, error = pixel_bolt.shake_run(code)
    steps, hushed = pixel_power.steps_for(steps, pixel_room["words"])

    def answer():
        return pixel_power.answer(mine, "shake", lv, "jump()", pixel_bolt.SHAKE_CHIPS)
    if error:
        return code_miss(mine, "🐞 " + error, answer, ran=False)
    if not steps:
        return code_miss(mine, "Only words from 💬 Say can show. Try  say(\"Wow!\")" if hushed else "Nothing happens yet. Add  jump()", answer, ran=False)
    if pixel_power.same(code, "shake") == pixel_power.same(pixel_bolt.SHAKE_STARTER, "shake"):
        room_event("shake", seat=spot["seat"], other=None, steps=steps)
        return code_miss(mine, "It works! Now change it, so it's yours.", answer, ran=True, charged=False)
    first = not all(shake_of(p, q))
    entry["shakes"].pop(q["id"], None)
    entry["shakes"][q["id"]] = code
    for old in list(entry["shakes"])[:-pixel_bolt.SHAKES_KEPT]:
        del entry["shakes"][old]
    a, b = shake_of(p, q)
    done = bool(a and b)
    together = spot["loc"] == other["loc"]
    if done and together:
        room_high_five(p, spot, other["seat"], again=True)
    elif together:
        room_event("shake", seat=spot["seat"], other=other["seat"], steps=a)
    pixel_save_soon()
    why = pixel_power.charges(mine, "shake", code)
    won = []
    if done and first and q["id"] not in entry.get("shaken", []):
        for kid, friend in ((p, q), (q, p)):
            pixel_entry(kid).setdefault("shaken", []).append(friend["id"])
            pixel_entry(kid)["shake_count"] += 1
            pixel_pay(kid, pixel_bolt.SHAKE_COINS, play=False)
        power_charge(q, "code")
        pixel_feed_add(f"🤝 {hang_name(p)} and {hang_name(q)} made a secret handshake!")
        pixel_power.keep(mine, "shake", code)
        mine["misses"] = 0
        bars, won = power_charge(p, "code"), [pixel_bolt.SHAKE_COINS]
        room_event("shakedone", seat=spot["seat"], other=other["seat"], coins=pixel_bolt.SHAKE_COINS)
    elif why:
        return code_miss(mine, f"It works! {why}", answer, ran=True, charged=False)
    else:
        bars, _ = code_charged(p, mine, "shake", code)
    return {"ok": True, "ran": True, "charged": True, "bars": bars, "done": done,
            "message": (f"🤝 You have a secret handshake! +{won[0]} 🪙 each" if won else "🤝 New handshake! High-five to see it." if done
                        else f"⭐ Saved! Now {name} adds a part.")
                       + (" Some words are hidden: only words from 💬 Say can show." if hushed else "")}


TINKER_COINS, TINKER_PAID = 3, 10      # coins for a new version of a toy, for the first few things coded each day
TOY_WORDS = {"splash": "fountain", "bounce": "bouncer", "apples": "apple tree", "bells": "bells", "cake": "cake", "petals": "flowers",
             "sand": "sand castle", "coconut": "palm tree", "sparks": "campfire", "fireflies": "fireflies", "stars": "stars",
             "snow": "snow tree", "candy": "candy tree", "rocket": "rocket", "bubbles": "bubbles",
             "gavel": "gavel", "case": "case board", "order": "order board", "oven": "pizza oven", "lesson": "blackboard",
             "schoolbell": "school bell", "checkup": "check-up chart", "plaster": "first aid box", "wish": "wish list", "sleigh": "sleigh"}


def room_toy(spot, name, steps=None):
    more = {"steps": steps} if steps else {}
    if name in pixel.PLACE_CARDS:       # ⚖️ 🍕 📚 🩺 🎁 a board hands the pal a card to act out, the same one on every screen
        more["text"] = random.choice(pixel.PLACE_CARDS[name])
    room_event("toy", seat=spot["seat"], name=name, x=spot["x"], y=spot["y"], **more)


def pixel_online_touch(p, view, mission="", now=None, lines=0, hand=False):
    """A page said hello: start (or keep) the clocks the Needs you card reads."""
    now = time.time() if now is None else now
    firsts = pixel_firsts(pixel_entry(p))
    on = pixel_online.get(p["id"])
    if not on or now - on["seen"] > ONLINE_GONE:          # back after a gap: the clocks start again
        on = pixel_online[p["id"]] = {"since": now, "firsts": firsts, "firsts_since": now}
    if on["firsts"] != firsts:
        on["firsts"], on["firsts_since"] = firsts, now
    if 0 < now - on.get("seen", now) <= ONLINE_GONE:      # ⏱️ the time since their last hello goes to the screen they were on
        lesson_clock(p, on.get("view", ""), on.get("mission", ""), now - on["seen"])
    on["seen"], on["view"] = now, view if view in ONLINE_VIEWS else ""
    on["mission"] = mission if mission in pixel.LEVEL_BY_KEY else ""
    on["free"], on["lines"] = mission == "free", lines
    on["hand"] = (on.get("hand") or now) if hand and view == "stage" else 0       # ✋ since when their page has said "put your hand up"


def lesson_clock(p, view, mission, secs):
    """⏱️ Adds time to today's record for one student: seconds on each screen, and on each mission while coding.
    For the teacher's 📝 Today table. Kept with the day's other counts, so it lasts as long as they do."""
    kid = pixel_day_kid(p)
    clock = kid.setdefault("secs", {})
    where = view if view in ONLINE_VIEWS else "other"
    clock[where] = round(clock.get(where, 0) + secs)
    if where == "stage" and mission in pixel.LEVEL_BY_KEY:
        on = kid.setdefault("on", {})
        on[mission] = round(on.get(mission, 0) + secs)
    lesson = pixel_class.get("lesson")
    if where == "stage" and lesson and lesson.get("mins"):       # 📚 Lesson time's minutes on Code
        coded = lesson.setdefault("coded", {})
        coded[p["id"]] = round(coded.get(p["id"], 0) + secs)


def today_time(kid):
    """One student's ⏱️ part of the 📝 Today table: minutes on each screen, and the mission that took longest."""
    clock, on, miss = kid.get("secs") or {}, kid.get("on") or {}, kid.get("miss") or {}
    mins = {where: round(clock.get(where, 0) / 60) for where in ("stage", "draw", "hang", "bake", "other")}
    worth = [k for k in set(on) | set(miss) if k in pixel.LEVEL_BY_KEY and (on.get(k, 0) >= 60 or miss.get(k, 0))]     # a glance at a mission isn't news
    hard = max(worth, key=lambda k: (on.get(k, 0), miss.get(k, 0)), default=None)
    return {"mins": mins, "hard": {"name": pixel.LEVEL_BY_KEY[hard]["name"], "min": round(on.get(hard, 0) / 60), "misses": miss.get(hard, 0)} if hard else None}


def pixel_need(p, row, now=None):
    """Why the teacher might walk over to someone online now, or None.
    One reason each: 3 misses, then no code yet, then a long time without a new mission."""
    now = time.time() if now is None else now
    on = pixel_online.get(p["id"])
    if not on or now - on["seen"] > ONLINE_GONE:
        return None
    view = ONLINE_VIEWS.get(on["view"], "")
    if row["misses"] >= 3:
        return {"why": "misses", "min": 0, "text": f"🔴 {row['misses']} tries in a row went wrong on {row['level_name']}"}
    if on.get("hand") and now - on["hand"] >= NEED_HAND:
        mins = int((now - on["hand"]) // 60)
        return {"why": "hand", "min": mins, "text": f"✋ Stuck on one line of {row['level_name']} for {mins} min · their screen says to put a hand up"}
    if row["place"] == "not" and now - on["since"] >= NEED_NO_CODE:
        mins = int((now - on["since"]) // 60)
        return {"why": "nocode", "min": mins, "text": f"🌱 No code run yet · on for {mins} min" + (f", {view}" if view else "")}
    if row["place"] not in ("not", "done") and now - on["firsts_since"] >= NEED_NO_STAR:
        mins = int((now - on["firsts_since"]) // 60)
        return {"why": "slow", "min": mins, "text": f"🐢 {mins} min without finishing a mission · on {row['level_name']}" + (f", {view}" if view else "")}
    return None


def pixel_level_view(entry):
    """⭐ The pal's level, how far into it, and how many 🎡 spins are waiting."""
    level, into, need = pixel.pal_level(entry["earned"])
    view = {"level": level, "into": into, "need": need, "spins": max(0, level - entry["spun"])}
    if view["spins"] and (entry["spun"] + 1) % pixel.SPIN_GOLDEN_EVERY == 0:
        view["golden"] = True           # 🌟 the next spin is for a 5th level
    return view


def pixel_pay(p, coins, play=True, level=True):
    """Gives a student coins and returns how many they really got. Coins from
    playing stop at a daily limit. Coins from missions never do. `level` False
    is for the prize wheel's own coins, which don't count towards a level."""
    entry = pixel_entry(p)
    if play:
        day = pixel_play_day(entry)
        coins = max(0, min(coins, pixel_play_cap(entry) - day[1]))
        day[1] += coins
    entry["coins"] += coins
    if level and coins > 0:
        was = pixel.pal_level(entry["earned"])[0]
        entry["earned"] += coins
        now = pixel.pal_level(entry["earned"])[0]
        spot = pixel_room["here"].get(p["id"])
        if now > was and spot:        # ⭐ everyone in the Hang out sees the stars, and the new number on the name tag, and can clap
            spot.update(lv=now, cheer_until=time.time() + LEVELUP_CLAP)
            room_event("levelup", seat=spot["seat"], level=now, by=hang_name(p))
        if now > was:                 # 📋 for today's recap: how many level ups, and the highest pal
            day, kid = pixel_day(), pixel_day_kid(p)
            day["levels"] = day.get("levels", 0) + now - was
            kid["top_level"] = max(kid.get("top_level", 0), now)
        if now > was and now // pixel.LEVEL_FEED_EVERY > was // pixel.LEVEL_FEED_EVERY:
            pixel_feed_add(f"⭐ {hang_name(p)}'s pal reached level {now // pixel.LEVEL_FEED_EVERY * pixel.LEVEL_FEED_EVERY}!")
    return coins


def pixel_draw_pay(p, before, saved):
    """🎨 Play coins for drawing: a few for every DRAW_SQUARES squares a drawing gains over
    where it started (so picking a gallery pal pays nothing by itself), and some for
    finishing a colour-by-numbers picture. Returns the coins paid."""
    entry = pixel_entry(p)
    painted = sum(ch != "." for ch in saved["frames"][0])
    marks = entry.setdefault("draw_pay", {})        # drawing key: [squares at the start, steps paid]
    for key in [k for k in marks if not any(d["key"] == k for d in entry["drawings"])]:
        del marks[key]                              # deleted drawings
    start, paid = marks.setdefault(saved["key"], [painted, 0])
    steps = max(0, painted - start) // pixel.DRAW_SQUARES
    coins = 0
    if steps > paid:
        marks[saved["key"]][1] = steps
        coins += pixel_pay(p, pixel.COINS_DRAW * (steps - paid))
    if before and before.get("guide") and not saved.get("guide"):
        coins += pixel_pay(p, pixel.COINS_NUMBERS)
    return coins


def pixel_spin(p):
    """🎡 One spin of the prize wheel for a level up. The server picks the slot; the page
    turns the wheel to land on it."""
    entry = pixel_entry(p)
    if pixel_level_view(entry)["spins"] <= 0:
        return {"error": "Level up to spin again! Every coin you earn fills your ⭐ level."}
    entry["spun"] += 1
    golden = entry["spun"] % pixel.SPIN_GOLDEN_EVERY == 0
    slots = pixel.SPIN_SLOTS
    slot = random.choices(range(len(slots)), weights=[s[2] for s in slots])[0]
    kind, coins, _ = slots[slot]
    prize = {"slot": slot, "kind": kind}
    if kind == "wear":
        left = [k for k in pixel.BOX_GIFTS if k not in pixel_owned(entry)]
        if left:
            prize["key"] = random.choice(left)
            prize["name"] = pixel.GIFTS[prize["key"]]["name"]
            entry["gifts"].append(prize["key"])
        else:
            prize.update(kind="coins", coins=pixel.SPIN_WEAR_COINS)
    elif kind == "egg":
        if len(entry["eggs"]) < pixel.EGG_MAX and len(entry["pets"]) + len(entry["eggs"]) < pixel.PET_MAX:
            prize.update(egg="egg", name=pixel.EGGS["egg"]["name"])
            entry["eggs"].append({"egg": "egg", "warm": 0})
        else:
            prize.update(kind="coins", coins=pixel.SPIN_EGG_COINS)
    else:
        prize["coins"] = coins
    if prize["kind"] == "coins":
        if golden:
            prize.update(coins=prize["coins"] * 2, golden=True)
        if coins == max(s[1] or 0 for s in slots):
            pixel_feed_add(f"💰 {hang_name(p)} hit the JACKPOT on the prize wheel!")
        pixel_pay(p, prize["coins"], play=False, level=False)
    pixel_save_soon()
    return {"ok": True, "prize": prize, "coins": entry["coins"], "gifts": pixel_owned(entry),
            "eggs": entry["eggs"], "lv": pixel_level_view(entry)}


def pixel_quiz_today(p):
    """🔮 Today's quiz for a student, picked the first time it's asked for today, or None."""
    entry, today = pixel_entry(p), pixel_day_name()
    q = entry.get("quiz")
    if not isinstance(q, dict) or q.get("day") != today:
        finished = [k for k, stars in entry["solved"].items() if (stars or [False])[0]]
        old = quiz_old(entry, finished)
        keys = pixel.quiz_pick(finished, random.Random(f"{today}:{p['id']}"), old)
        if not keys:
            return None
        q = entry["quiz"] = {"day": today, "keys": keys, "got": [None] * len(keys),
                             "old": [kind == "guess" and key in old for kind, key in keys]}
    return q


def quiz_old(entry, finished):
    """🔁 Missions finished QUIZ_OLD_DAYS or more ago. A mission finished before dates were kept counts as old."""
    on = entry.get("finished_on", {})
    cut = time.strftime("%Y-%m-%d", time.localtime(time.time() - pixel.QUIZ_OLD_DAYS * 86400))
    return {k for k in finished if on.get(k, "") <= cut}


def quiz_forgets():
    """🔁 For the teacher: the chapters whose "Remember this?" questions the class gets wrong most,
    as [{"key", "icon", "name", "py", "wrong", "asked"}], worst first, only chapters someone got wrong."""
    totals = {}
    for q in players.values():
        for ch, (right, asked) in ((q.get("pixel") or {}).get("remember") or {}).items():
            t = totals.setdefault(ch, [0, 0])
            t[0] += asked - right
            t[1] += asked
    rows = [dict(key=ch["key"], icon=ch["icon"], name=ch["name"], py=pixel.CHAPTER_PY.get(ch["key"], ""),
                 wrong=totals[ch["key"]][0], asked=totals[ch["key"]][1]) for ch in pixel.CHAPTERS if totals.get(ch["key"], [0])[0]]
    return sorted(rows, key=lambda r: (-r["wrong"] / r["asked"], -r["wrong"]))[:5]


def pixel_quiz_left(p):
    """How many of today's quiz questions are still to answer (0 if there's no quiz)."""
    q = pixel_quiz_today(p)
    return sum(g is None for g in q["got"]) if q else 0


def pixel_quiz_teacher(entry):
    """For the teacher: today's quiz as [right, answered, questions], or None if not started today."""
    q = entry.get("quiz")
    if not isinstance(q, dict) or q.get("day") != pixel_day_name():
        return None
    return [sum(g is True for g in q["got"]), sum(g is not None for g in q["got"]), len(q["got"])]


def pixel_quiz_view(q):
    old = q.get("old") or [False] * len(q["keys"])
    return {"questions": [dict(pixel.quiz_question(kind, key), old=was) for (kind, key), was in zip(q["keys"], old)], "got": q["got"],
            "coins": pixel.QUIZ_COINS, "all": pixel.QUIZ_ALL}


def pixel_quiz(p, data):
    """🔮 Pip's Quiz. With no answer it says today's questions; with one it marks it, once."""
    q = pixel_quiz_today(p)
    if not q:
        return {"error": f"Finish {pixel.QUIZ_AFTER} missions and Pip will have a quiz for you!"}
    n, choice = data.get("n"), data.get("choice")
    if n is None:
        return {"quiz": pixel_quiz_view(q)}
    if type(n) is not int or not 0 <= n < len(q["keys"]) or type(choice) is not int:
        return {"error": "Pick an answer."}
    if q["got"][n] is not None:
        return {"error": "You answered that one already.", "quiz": pixel_quiz_view(q)}
    kind, key = q["keys"][n]
    right, answer, why = pixel.quiz_check(kind, key, choice)
    q["got"][n] = right
    if (q.get("old") or [False] * len(q["keys"]))[n]:        # 🔁 how well old ideas stick, for the teacher
        ch = pixel.CHAPTERS[pixel.LEVEL_BY_KEY[key]["chapter"]]["key"]
        tally = pixel_entry(p).setdefault("remember", {}).setdefault(ch, [0, 0])
        tally[0] += bool(right)
        tally[1] += 1
    coins = pixel.QUIZ_COINS if right else 0
    finished = all(g is not None for g in q["got"])
    perfect = finished and all(q["got"])
    if perfect:
        coins += pixel.QUIZ_ALL
        pixel_feed_add(f"🔮 {hang_name(p)} got every question right in Pip's Quiz!")
        room_event("learned", what="quiz", by=hang_name(p))
    if finished:
        day, kid = pixel_day(), pixel_day_kid(p)
        kid["quiz"] = kid.get("quiz", 0) + 1
        day["quizzes"] = day.get("quizzes", 0) + 1
        if perfect:
            kid["quiz_perfect"] = kid.get("quiz_perfect", 0) + 1
            day["quiz_perfect"] = day.get("quiz_perfect", 0) + 1
    paid = pixel_pay(p, coins, play=False) if coins else 0
    pixel_save_soon()
    return {"right": right, "answer": answer, "why": why, "coins": paid, "perfect": perfect, "finished": finished,
            "quiz": pixel_quiz_view(q), "total": pixel_entry(p)["coins"], "lv": pixel_level_view(pixel_entry(p))}


def pixel_check_get(p, gate):
    """🔮 The check before mission `gate`, made the first time it's needed and kept."""
    checks = pixel_entry(p).setdefault("checks", {})
    c = checks.get(gate)
    if not isinstance(c, dict) or not c.get("qs"):
        c = checks[gate] = {"qs": [{"kind": kind, "key": key, "picks": [], "done": False}
                                   for kind, key in pixel.check_pick(gate, random.Random(f"{p['id']}:{gate}"))]}
    return c


def pixel_check_passed(entry, gate):
    c = (entry.get("checks") or {}).get(gate)
    return isinstance(c, dict) and bool(c.get("qs")) and all(q["done"] for q in c["qs"])


def pixel_check_due(entry):
    """The mission a check is holding shut for this student, or None."""
    first = pixel_first_open(entry)
    gate = pixel.LEVEL_ORDER[first]
    return gate if pixel_check_blocks(entry, first) and pixel_frontier(entry) < first else None


def pixel_check_view(entry, gate):
    c = entry["checks"][gate]
    g = pixel.LEVEL_ORDER.index(gate)
    block = pixel.LEVEL_ORDER[max(0, g - pixel.CHECK_EVERY):g]
    out = []
    for q in c["qs"]:
        row = dict(pixel.quiz_question(q["kind"], q["key"]), done=q["done"], picks=q["picks"], review=q["key"] not in block)
        right, answer, why = pixel.quiz_check(q["kind"], q["key"], -1)
        if q["done"]:
            row.update(answer=answer, why=why)
        elif q["picks"]:
            row["hint"] = pixel.CHECK_GUESS_HINT if q["kind"] == "guess" else why
            if q["kind"] == "bug" and len(q["picks"]) >= 2:
                row["glow"] = answer          # after two misses, the bug's line lights up
        out.append(row)
    return {"unlocks": gate, "name": pixel.LEVEL_BY_KEY[gate]["name"], "questions": out, "coins": pixel.QUIZ_COINS}


def pixel_check(p, data):
    """🔮 Pip's check. With no answer it says the questions; with one it marks it. A wrong
    pick gets a hint and another go, so the check always ends with every answer found."""
    entry = pixel_entry(p)
    gate = pixel_check_due(entry)
    if not gate:
        return {"error": "No check right now. Keep coding!", "state": pixel_state(p)}
    c = pixel_check_get(p, gate)
    n, choice = data.get("n"), data.get("choice")
    if n is None:
        return {"check": pixel_check_view(entry, gate)}
    if type(n) is not int or not 0 <= n < len(c["qs"]) or type(choice) is not int:
        return {"error": "Pick an answer."}
    q = c["qs"][n]
    if q["done"]:
        return {"error": "You found that one already.", "check": pixel_check_view(entry, gate)}
    right = pixel.quiz_check(q["kind"], q["key"], choice)[0]
    if choice in q["picks"]:
        return {"right": False, "check": pixel_check_view(entry, gate)}
    q["picks"].append(choice)
    q["done"] = right
    coins = pixel.QUIZ_COINS if right and len(q["picks"]) == 1 else 0
    passed = all(x["done"] for x in c["qs"])
    if passed:
        kid = pixel_day_kid(p)
        kid["checks"] = kid.get("checks", 0) + 1
        entry["active"] = int(time.time())
    paid = pixel_pay(p, coins, play=False) if coins else 0
    pixel_save_soon()
    out = {"right": right, "coins": paid, "passed": passed, "check": pixel_check_view(entry, gate),
           "total": entry["coins"], "lv": pixel_level_view(entry)}
    if passed:
        out["state"] = pixel_state(p)
    return out


def pixel_has(entry, key):
    """Whether a student has this piece of furniture, wall or floor."""
    item = pixel.FURNITURE.get(key) or pixel.HOME_WALLS.get(key) or pixel.HOME_FLOORS.get(key)
    return bool(item) and (pixel.home_free(item) or key in entry["stuff"])


def pixel_cap(entry, which):
    """(how many this student can have, what to say to get more). The limit grows with their
    ⭐ level, which coding missions fill up."""
    level = pixel.pal_level(entry["earned"])[0]
    more = pixel.cap_at(which, level + 1)
    return pixel.cap_at(which, level), f"Get to ⭐ level {level + 1} with coding missions and you can have {more}!"


def pixel_copies(entry, key):
    """How many of this piece of furniture a student has. Free things come one each."""
    return entry["stuff"].count(key) or int(pixel_has(entry, key))


def home_of(entry):
    home = entry.setdefault("home", {})
    if "id" not in home:            # a number is what travels, because a player id works as a login
        pixel_class["homes"] = pixel_class.get("homes", 0) + 1
        home["id"] = pixel_class["homes"]
    for key, value in (("wall", "w_cream"), ("floor", "f_wood"), ("items", []), ("art", []), ("rooms", []),
                       ("hearts", []), ("level", 0), ("item_seq", 0)):
        home.setdefault(key, value)
    for key in entry["stuff"]:          # a room bought in the shop is built the first time it's needed
        if key in pixel.HOME_ROOMS and not any(r["key"] == key for r in home["rooms"]):
            pixel_class["homes"] = pixel_class.get("homes", 0) + 1
            home["rooms"].append({"key": key, "id": pixel_class["homes"], "wall": "w_cream", "floor": "f_wood", "items": [], "art": []})
    for room in home["rooms"]:
        kind = pixel.HOME_ROOMS[room["key"]]
        if not room.get("styled"):      # rooms are built with their own look (and rooms from before that get it now)
            room["styled"] = True
            if (room["wall"], room["floor"]) == ("w_cream", "f_wood"):
                room["wall"], room["floor"] = kind["wall"], kind["floor"]
            entry["stuff"] += [k for k in (kind["wall"], kind["floor"]) if not pixel_has(entry, k)]
    if "top" not in home and any(r["key"] == "r_tree" for r in home["rooms"]):     # the Treehouse's ladder goes up to it
        pixel_class["homes"] = pixel_class.get("homes", 0) + 1
        top = pixel.TREETOP
        home["top"] = {"key": "r_treetop", "id": pixel_class["homes"], "wall": top["wall"], "floor": top["floor"], "items": [], "art": []}
        entry["stuff"] += [k for k in (top["wall"], top["floor"]) if not pixel_has(entry, k)]
    home_plan_fill(home)
    for room in home_rooms(home):       # each piece out has its own number, as there can be more than one of a thing
        for item in room["items"]:
            if "id" not in item:
                home["item_seq"] += 1
                item["id"] = home["item_seq"]
    return home


# ---- 🏗️ The house plan: where each room stands in the dollhouse (pixel.HOUSE_W) ---------
def room_slot(room):
    """A room's spot as one number: the screens of a home are laid out a floor at a time,
    from the ground up, and then the ⛏️ basement floor."""
    column, floor = room["at"]
    return (floor if floor >= 0 else pixel.HOUSE_H - 1 - floor) * pixel.HOUSE_W + column


def home_plan_rules(rooms):
    """What the house plan needs to know about these rooms: whether the home has a ⛏️
    basement to put rooms in ("dug"), and which rooms have to stay down there ("deep")."""
    deep = [n for n, room in enumerate(rooms) if pixel.HOME_ROOMS.get(room.get("key"), {}).get("deep")]
    return {"dug": bool(deep), "deep": deep}


def home_plan_problem(spots, dug=False, deep=()):
    """Why rooms at these spots ([column, floor] each, the Living room first) can't make a
    home, in words for a child. None when they can. With `dug`, rooms can go down to
    floor -HOUSE_DEEP, and the rooms numbered in `deep` must."""
    taken, low = set(), -pixel.HOUSE_DEEP if dug else 0
    for spot in spots:
        if not (isinstance(spot, (list, tuple)) and len(spot) == 2 and all(type(v) is int for v in spot)):
            return "bad"
        column, floor = spot
        if not (0 <= column < pixel.HOUSE_W and low <= floor < pixel.HOUSE_H):
            return "That's past the edge of your house."
        if (column, floor) in taken:
            return "Two rooms can't be in the same spot."
        taken.add((column, floor))
    if spots[0][1] != 0:
        return "The Living room has the front door, so it stays on the ground."
    if any(floor < 0 and (column, floor + 1) not in taken for column, floor in taken):
        return "A room in the basement has to be under a room on the ground."
    ground = sorted(column for column, floor in taken if floor == 0)
    if ground != list(range(ground[0], ground[0] + len(ground))):
        return "Rooms on the ground have to touch each other, side by side."
    if any(floor > 0 and (column, floor - 1) not in taken for column, floor in taken):
        return "A room upstairs needs a room under it to stand on."
    if any(n < len(spots) and spots[n][1] >= 0 for n in deep):
        return "That room is underground. It has to stay in the basement."
    return None


def home_plan_settle(spots):
    """Rooms can't float, and the ground floor has no gaps: like building blocks, each room
    drops down onto the room under it (or onto the ground), then the columns slide together.
    Returns the spots the rooms end up in."""
    spots = [list(spot) for spot in spots]
    for column in {column for column, floor in spots}:
        stack = sorted((floor, n) for n, (c, floor) in enumerate(spots) if c == column and floor >= 0)
        for floor, (_, n) in enumerate(stack):
            spots[n][1] = floor
        under = sorted(((floor, n) for n, (c, floor) in enumerate(spots) if c == column and floor < 0), reverse=True)
        for floor, (_, n) in enumerate(under):          # ⛏️ the basement: rooms go up, as close under the ground as they can
            spots[n][1] = -1 - floor
    columns = sorted({column for column, floor in spots})      # a basement room keeps its column, roof or not
    slide = {column: columns[0] + i for i, column in enumerate(columns)}
    for spot in spots:
        spot[0] = slide[spot[0]]
    return spots


def home_free_spot(spots, above=None, dug=False, deep=False):
    """Where a new room goes when it's built: on top of `above` if asked and there's room,
    else on the ground at the right end, then the left end, then upstairs, lowest first,
    then in the basement if there is one. A `deep` room only goes in the basement, under
    the Living room if it can."""
    taken = {tuple(spot) for spot in spots}
    ground = [column for column, floor in taken if floor == 0] or [-1]
    under = [(column, -1) for column in sorted(ground, key=lambda c: (c != spots[0][0], c))]
    tries = under if deep else ([(above[0], above[1] + 1)] if above else []) + [(max(ground) + 1, 0), (min(ground) - 1, 0)] + \
            [(column, floor) for floor in range(1, pixel.HOUSE_H) for column in range(pixel.HOUSE_W) if (column, floor - 1) in taken] + \
            (under if dug else [])
    for column, floor in tries:
        if (column, floor) not in taken and not home_plan_problem(list(spots) + [[column, floor]], dug):
            return [column, floor]
    return None


def home_plan_fill(home):
    """Gives every room of a home its spot. Homes from before the plan (rooms in a row) start
    as that row on the ground, going upstairs once the ground is full; the Treetop starts on
    top of the Treehouse."""
    rooms = home_rooms(home)
    rules = home_plan_rules(rooms)
    if not home_plan_problem([r.get("at") for r in rooms], **rules):
        return
    spots = []
    for n, room in enumerate(rooms):
        at = room.get("at")
        if n and at and not home_plan_problem(spots + [at], rules["dug"], [k for k in rules["deep"] if k <= n]):
            spots.append(list(at))
            continue
        tree = next((r for r in rooms[:n] if r.get("key") == "r_tree"), None) if room.get("key") == "r_treetop" else None
        spot = [0, 0] if not n else home_free_spot(spots, tree and tree["at"], rules["dug"], n in rules["deep"])
        if spot is None:        # an underground room with no ground room above it left (an old save): the ground, not a crash
            spot = home_free_spot(spots, None, rules["dug"])
        spots.append(spot)
        room["at"] = spots[-1]
    for room, spot in zip(rooms, spots):
        room["at"] = spot


def home_room_at(home, x):
    """Which room of a home a spot along it is in, or None if no room stands there."""
    slot = int(x // pixel.PLACE_W)
    return next((n for n, room in enumerate(home_rooms(home)) if room_slot(room) == slot), None)


def room_left(home, n):
    """Where room n of a home starts, along the home's screens."""
    return room_slot(home_rooms(home)[n]) * pixel.PLACE_W


def home_run(home, x, shut=()):
    """The rooms side by side on the floor at x, as (first screen, last screen): a pal walks
    from one to the next through the doorways. The screens in `shut` are 🗝️ locked rooms:
    a pal stops at their door, unless it's in one already."""
    slot = int(x // pixel.PLACE_W)
    taken = {room_slot(room) for room in home_rooms(home)} - (set(shut) - {slot})
    if slot not in taken:
        slot = room_slot(home)
    floor, first, last = slot // pixel.HOUSE_W, slot, slot
    while first % pixel.HOUSE_W and first - 1 in taken:
        first -= 1
    while (last + 1) % pixel.HOUSE_W and last + 1 in taken:
        last += 1
    return first, last


def home_rooms(home):
    """Every room in a home, in order along the row: the first one, then the ones bought,
    then the Treetop if there is one."""
    return [home] + home.get("rooms", []) + ([home["top"]] if "top" in home else [])


def room_kind(room):
    return room.get("key", "living")


def home_points(entry):
    """What a home's level goes by: the things out in it (a drawing with code counts
    twice), the rooms built, and hearts from visitors."""
    home = home_of(entry)
    rooms = home_rooms(home)
    things = sum(len(r["items"]) + sum(1 + bool(entry["things"].get(a["key"])) for a in r["art"]) for r in rooms)
    return things + pixel.ROOM_POINTS * (len(rooms) - 1) + min(len(home["hearts"]), pixel.HEART_POINTS_MAX)


def home_grow(p):
    """Moves a home up a level when it has the points, and hands over the prizes.
    Levels are kept once reached. Returns the new level's name, if there is one."""
    entry = pixel_entry(p)
    home = home_of(entry)
    level = pixel.home_level(home_points(entry))
    if level <= home["level"]:
        return None
    home["level"] = level
    entry["stuff"] += [key for key in pixel.home_prizes(level) if key not in entry["stuff"]]
    name = pixel.HOME_LEVELS[level][0]
    pixel_feed_add(f"🏡 {hang_name(p)}'s home is a {name} now!")
    room_event("home", loc=home["id"])
    return name


def room_span(spot):
    """Where a pal can walk, from and to: the whole world, or at home the rooms side by side
    on the floor it's on. Stairs go between floors."""
    owner = home_owner(spot["loc"]) if spot["loc"] else None
    if owner:
        home = home_of(pixel_entry(owner))
        first, last = home_run(home, spot["x"], [room_slot(r) for r in secret_shut(home, owner, spot)])
        return first * pixel.PLACE_W + 8, (last + 1) * pixel.PLACE_W - 8
    if spot["loc"] and island_owner(spot["loc"]):        # 🏝️ an island: past the dock, to the far beach
        return pixel_island.DOCK_X + 22, room_width(spot) - 8
    return 8, room_width(spot) - 8


def room_climb(spot, data):
    """Up the stairs to the room on top, or down them to the room below ("way"). With
    `room`, a pal goes straight to the middle of that room of the home it's in, which is
    what the room buttons and the 🏗️ House plan do."""
    owner = home_owner(spot["loc"]) if spot["loc"] else None
    if not owner:
        return {"error": "There are no stairs here."}
    home = home_of(pixel_entry(owner))
    rooms, n = home_rooms(home), data.get("room")
    here = home_room_at(home, spot["x"])
    floor_was = rooms[here if here is not None else 0]["at"][1]
    if type(n) is int and 0 <= n < len(rooms) and rooms[n] in secret_shut(home, owner, spot):
        return {"error": "🗝️ The Secret room is locked! Type the password to go in.", "secret": n}
    if type(n) is int and 0 <= n < len(rooms):
        to, x, y = n, room_left(home, n) + pixel.PLACE_W // 2, .45
    else:
        column, floor = rooms[here if here is not None else 0]["at"]
        up = data.get("way") != "down"
        to = next((k for k, r in enumerate(rooms) if r["at"] == [column, floor + (1 if up else -1)]), None)
        if to is None:
            return {"error": "There are no stairs that way."}
        if rooms[to] in secret_shut(home, owner, spot):
            return {"error": "🗝️ The Secret room is locked! Type the password to go in.", "secret": to}
        stairs = pixel.stairs_x(floor if up else floor - 1)      # the same stairs, seen from the top or the bottom
        x, y = room_left(home, to) + stairs + (30 if stairs < pixel.PLACE_W // 2 else -30), .2
    spot["x"], spot["y"], spot["rest"] = x, y, None
    spot.pop("bite", None)
    room_event("go", seat=spot["seat"], x=spot["x"], y=spot["y"], snap=True)
    return {"ok": True, "room": to, "name": room_name(rooms[to]), "up": rooms[to]["at"][1] > floor_was}


def room_plan(p, spot, data):
    """🏗️ Moves one room of this student's home to another spot in the house plan. If a
    room is there already, the two swap. Then the rooms settle (home_plan_settle), and
    anyone in a room that moved goes with it."""
    entry = pixel_entry(p)
    home = home_of(entry)
    if spot["loc"] != home["id"]:
        return {"error": "Go to your own home to move its rooms."}
    rooms, n, at = home_rooms(home), data.get("room"), data.get("at")
    if type(n) is not int or not 0 <= n < len(rooms) or not isinstance(at, list) or len(at) != 2 or any(type(v) is not int for v in at):
        return {"error": "bad"}
    rules = home_plan_rules(rooms)
    if not (0 <= at[0] < pixel.HOUSE_W and (-pixel.HOUSE_DEEP if rules["dug"] else 0) <= at[1] < pixel.HOUSE_H):
        return {"error": "That's past the edge of your house."}
    spots = [list(room["at"]) for room in rooms]
    other = next((k for k, spot_ in enumerate(spots) if spot_ == at), None)
    old, spots[n] = spots[n], list(at)
    if other is not None:
        spots[other] = old
    if spots[0][1]:
        return {"error": "The Living room has the front door, so it stays on the ground."}
    spots = home_plan_settle(spots)
    if home_plan_problem(spots, **rules):
        return {"error": home_plan_problem(spots, **rules)}
    moves = {room_slot(room): room_slot({"at": spot_}) for room, spot_ in zip(rooms, spots)}
    for room, spot_ in zip(rooms, spots):
        room["at"] = spot_
    for s in pixel_room["here"].values():
        slot = int(s["x"] // pixel.PLACE_W)
        if s["loc"] == home["id"] and moves.get(slot, slot) != slot:
            s["x"] += (moves[slot] - slot) * pixel.PLACE_W
            room_event("go", loc=home["id"], seat=s["seat"], x=s["x"], y=s["y"], snap=True)
    room_event("home", loc=home["id"])
    pixel_save_soon()
    return {"ok": True}


# ---- 🗝️ The Secret room: its owner can give it a password, and friends have to type it ------
def secret_word(text):
    """A password as it's checked: small letters, no spaces at the ends or doubled."""
    return " ".join(str(text).lower().split())


def spot_player(spot):
    return players.get(next((pid for pid, s in pixel_room["here"].items() if s is spot), None))


def secret_shut(home, owner, spot):
    """The rooms of a home that are 🗝️ locked for this pal: a Secret room with a password,
    unless it's the owner's own, or the pal typed the password while in the Hang out."""
    if not spot or spot_player(spot) is owner:
        return []
    return [r for r in home["rooms"] if r.get("password") and r["id"] not in spot.get("keys", [])]


def room_secret(p, spot, data):
    """🗝️ The owner sets (or with "" takes off) the Secret room's password. A friend in the
    home types it ("try") to go in. Right, and the room stays open to them while they're here."""
    secret_room = lambda home: next((r for r in home["rooms"] if r["key"] == "r_secret"), None)
    word = data.get("password")
    if not isinstance(word, str) or len(word) > pixel.SECRET_MAX:
        return {"error": f"A password can be up to {pixel.SECRET_MAX} letters long."}
    if not data.get("try"):
        home = home_of(pixel_entry(p))
        room = secret_room(home)
        if not room:
            return {"error": "Build a 🗝️ Secret room first. It's in the 🛍️ Shop, under 🔨 Rooms."}
        room["password"] = secret_word(word)
        if not room["password"]:
            room.pop("password")
        room_event("home", loc=home["id"])
        pixel_save_soon()
        return {"ok": True, "password": room.get("password", "")}
    owner = home_owner(spot["loc"]) if spot["loc"] else None
    room = owner and secret_room(home_of(pixel_entry(owner)))
    if not room or owner is p:
        return {"error": "bad"}
    tries = [t for t in spot.get("secret_tries", []) if t > time.time() - 60]
    if len(tries) >= pixel.SECRET_TRIES and not no_wait(p):
        return {"error": "🤫 Too many guesses! Wait a minute, or ask your friend for the password."}
    if room.get("password") and secret_word(word) != room["password"]:
        spot["secret_tries"] = tries + [time.time()]
        return {"error": f"🤫 That's not it! Ask {hang_name(owner)} for the password."}
    spot.setdefault("keys", []).append(room["id"])
    rooms = home_rooms(home_of(pixel_entry(owner)))
    went = room_climb(spot, {"room": rooms.index(room)})
    room_event("fx", loc=spot["loc"], seat=spot["seat"], name="stars", x=spot["x"])
    room_event("home", loc=spot["loc"])         # their screen gets the room without its lock
    return dict(went, opened=True)


# ---- ⛏️ Digging in the Basement, and 🎯 the Home goals book ------------------------------
def dig_today(entry):
    """[day, digs so far that day]."""
    day = entry["dig_day"]
    if day[0] != pixel_day_name():
        day[:] = [pixel_day_name(), 0]
    return day


def dig_finds(entry):
    return [key for key in pixel.DIG_FINDS if key in entry["stuff"]]


def room_dig(p, spot):
    """⛏️ Digs at the dirt wall in your own Basement, DIG_DAY times a day. Something new goes
    into your things to put out. One you have already: the spade digs once more, and if that's
    one you have too, it pays a few coins."""
    entry = pixel_entry(p)
    home = home_of(entry)
    n = home_room_at(home, spot["x"]) if spot["loc"] == home["id"] else None
    if n is None or home_rooms(home)[n].get("key") != "r_basement":
        return {"error": "Dig at the dirt wall in your own ⛏️ Basement."}
    day = dig_today(entry)
    if day[1] >= pixel.DIG_DAY and not no_wait(p):
        return {"error": f"Your spade needs a rest! You can dig {pixel.DIG_DAY} times a day. Come back tomorrow. ⛏️"}
    if not no_wait(p):
        day[1] += 1
    entry["digs"] += 1
    keys, odds = list(pixel.DIG_FINDS), [odds for _, odds in pixel.DIG_FINDS.values()]
    find = random.choices(keys, odds)[0]
    if find in entry["stuff"]:
        find = random.choices(keys, odds)[0]
    new = find not in entry["stuff"]
    coins = 0
    if new:
        entry["stuff"].append(find)
    else:
        coins = pixel_pay(p, pixel.DIG_COINS)
    found = len(dig_finds(entry))
    if new and found == len(pixel.DIG_FINDS):
        pixel_feed_add(f"🦕 {hang_name(p)} dug up every treasure there is!")
    room_event("fx", loc=spot["loc"], seat=spot["seat"], name="stars" if new else "confetti", x=spot["x"])
    room_event("home", loc=home["id"])
    pixel_save_soon()
    return {"ok": True, "key": find, "name": pixel.FURNITURE[find]["name"], "icon": pixel.DIG_FINDS[find][0], "new": new, "coins": coins,
            "found": found, "of": len(pixel.DIG_FINDS), "left": pixel.DIG_DAY - day[1], "coins_now": entry["coins"], "stuff": entry["stuff"]}


def home_goal_counts(entry):
    """How far a home has got with each thing the 🎯 Home goals book counts (pixel.HOME_GOALS)."""
    home = home_of(entry)
    rooms = home_rooms(home)
    return {"things": home_things(home), "fullest": max(len(r["items"]) for r in rooms),
            "art": sum(len(r["art"]) + sum(1 for i in r["items"] if i.get("pic")) for r in rooms),
            "rooms": len(home["rooms"]), "upstairs": sum(r["at"][1] > 0 for r in rooms),
            "deep": int(home_plan_rules(rooms)["dug"]), "digs": entry["digs"], "finds": len(dig_finds(entry)),
            "hearts": len(home["hearts"]), "level": home["level"],
            "dreams": sum(key in entry["stuff"] for key, item in pixel.FURNITURE.items() if item.get("dream"))}


GOAL_ALL = {"rooms": len(pixel.HOME_ROOMS), "finds": len(pixel.DIG_FINDS)}      # a goal of None: every one there is


def home_goals_view(entry):
    """The 🎯 Home goals book: each goal, how far along it is, and whether its coins are collected."""
    counts, prizes = home_goal_counts(entry), {item["goal"]: key for key, item in pixel.FURNITURE.items() if item.get("goal")}
    out = []
    for key, icon, words, what, need, coins in pixel.HOME_GOALS:
        need = need or GOAL_ALL[what]
        out.append({"key": key, "icon": icon, "words": words, "have": min(counts[what], need), "need": need, "coins": coins,
                    "prize": prizes.get(key), "done": counts[what] >= need, "got": key in entry["goals"]})
    return out


def room_goal(p, key):
    """🎯 Collects a finished goal's coins (and its prize, if it has one). Once each."""
    entry = pixel_entry(p)
    goal = next((g for g in home_goals_view(entry) if g["key"] == key), None)
    if not goal:
        return {"error": "bad"}
    if goal["got"]:
        return {"error": "You got this one already! 🎉"}
    if not goal["done"]:
        return {"error": f"Not yet! {goal['words']}: {goal['have']} of {goal['need']}."}
    entry["goals"].append(key)
    coins = pixel_pay(p, goal["coins"], play=False)
    if goal["prize"] and goal["prize"] not in entry["stuff"]:
        entry["stuff"].append(goal["prize"])
    pixel_save_soon()
    return {"ok": True, "coins": coins, "coins_now": entry["coins"], "prize": goal["prize"], "stuff": entry["stuff"],
            "goals": home_goals_view(entry)}


home_owner_seen = {}     # room number -> who had it last time: checked again before it's trusted, so it can't go stale


def home_owner(number):
    has = lambda q: any(r.get("id") == number for r in home_rooms(q.get("pixel", {}).get("home", {})))
    q = home_owner_seen.get(number)
    if q is not None and players.get(q["id"]) is q and has(q):     # every page asks this on every poll: skip the class-wide hunt
        return q
    q = next((q for q in players.values() if has(q)), None)
    if q is not None:
        home_owner_seen[number] = q
    return q


# ---- 🎉 Open house: show the whole Hang out around your home ---------------------------
def home_things(home):
    """How many things are out in a home: furniture, and drawings on the walls."""
    return sum(len(room["items"]) + len(room["art"]) for room in home_rooms(home))


def openhouse_at(loc):
    """The open house in this home, if one is on."""
    return next((o for o in pixel_room.get("openhouses", []) if o["home"] == loc), None)


def openhouse_count(o):
    """How many friends are in the host's home right now (the host isn't a guest)."""
    return sum(1 for s in pixel_room["here"].values() if s["loc"] == o["home"] and s["seat"] != o["host"])


def openhouse_public(o, seat=None):
    """What every screen may know about an open house: no player ids."""
    now = time.time()
    return {"seat": o["host"], "name": o["host_name"], "count": openhouse_count(o),
            "until": o["until"], "invite_until": o["invite_until"],
            "left": max(0, math.ceil(o["until"] - now)), "mine": seat == o["host"]}


def openhouse_invite(spot):
    """The one-tap invite this pal can still take, if any (it fades after a few seconds)."""
    if not spot:
        return None
    now = time.time()
    if any(o["host"] == spot["seat"] for o in pixel_room.get("openhouses", [])):
        return None             # a host who walked out to a friend's house would close their own
    for o in pixel_room.get("openhouses", []):
        if (spot["seat"] in o["invited"] and now < o["invite_until"] and spot["loc"] != o["home"]):
            return {"seat": o["host"], "name": o["host_name"], "until": o["invite_until"],
                    "left": max(0, math.ceil(o["invite_until"] - now))}
    return None


def openhouse_finish(o, reason="ended"):
    """End one open house: clear the door, remember the cool-down, and pay the host
    a small once-a-day treat if friends came. Safe to call twice."""
    houses = pixel_room.get("openhouses", [])
    if o not in houses:
        return
    houses.remove(o)
    now = time.time()
    host = players.get(o.get("host_id"))
    if host:
        entry = pixel_entry(host)
        entry["openhouse_cool"] = now + OPENHOUSE_COOLDOWN
        if o.get("ever"):
            today = time.strftime("%Y-%m-%d", time.localtime(now))
            if entry.get("openhouse_day") != today:
                entry["openhouse_day"] = today
                pixel_pay(host, pixel.COINS_OPENHOUSE)
        pixel_save_soon()
    room_event("openhouse", loc=o["home"], phase="end", host=o["host"], host_name=o["host_name"],
               reason=reason, count=openhouse_count(o))


def openhouse_keep_up(now):
    """End open houses whose time is up, whose host has gone, or whose invite has faded."""
    for o in list(pixel_room.get("openhouses", [])):
        host_spot = next((s for s in pixel_room["here"].values() if s["seat"] == o["host"]), None)
        if not host_spot or host_spot["loc"] != o["home"]:
            openhouse_finish(o, "left")
        elif now >= o["until"]:
            openhouse_finish(o, "time")
        elif not o.get("invite_done") and now >= o["invite_until"]:
            o["invite_done"] = True
            room_event("openhouse", loc=None, phase="invite_end", host=o["host"], host_name=o["host_name"])


def openhouse_host_moved(spot):
    """The host has just changed place: if they left their home, the open house is over."""
    for o in list(pixel_room.get("openhouses", [])):
        if o["host"] == spot["seat"] and spot["loc"] != o["home"]:
            openhouse_finish(o, "left")


def openhouse_host_gone(seat):
    """The host left the Hang out: the open house is over."""
    for o in list(pixel_room.get("openhouses", [])):
        if o["host"] == seat:
            openhouse_finish(o, "left")


def room_openhouse_start(p, spot):
    now = time.time()
    entry = pixel_entry(p)
    home = home_of(entry)
    if spot["loc"] != home["id"]:
        return {"error": "Go to your own home to open it."}
    game = pixel_room.get("game")
    if game and game["phase"] in ("hiding", "playing", "dressing", "runway") and spot["seat"] in game["joined"]:
        return {"error": "Finish the game first, then open your home."}
    if home_things(home) < 3:
        return {"error": "Put 3 things out first!"}
    if any(o["host_id"] == p["id"] for o in pixel_room.get("openhouses", [])):
        return {"error": "Your open house is already on."}
    if len(pixel_room.get("openhouses", [])) >= OPENHOUSE_MAX:
        return {"error": "Two open houses are on right now. Try again in a few minutes."}
    cool = entry.get("openhouse_cool", 0)
    if now < cool and not no_wait(p):
        left = max(1, math.ceil(cool - now))
        wait = f"{math.ceil(left / 60)} min" if left >= 60 else f"{left} second{'s' if left != 1 else ''}"
        return {"error": f"Your last open house just ended. Try again in {wait}."}
    invited = [s["seat"] for s in pixel_room["here"].values()
               if s["seat"] != spot["seat"] and s["loc"] != home["id"]]
    o = {"host": spot["seat"], "host_id": p["id"], "host_name": hang_name(p), "home": home["id"],
         "until": now + OPENHOUSE_SECONDS, "invite_until": now + OPENHOUSE_INVITE_SECONDS,
         "invited": invited, "ever": [], "confetti_at": 0, "invite_done": False}
    pixel_room.setdefault("openhouses", []).append(o)
    room_event("openhouse", loc=None, phase="invite", host=o["host"], host_name=o["host_name"],
               home=o["home"], until=o["until"], invite_until=o["invite_until"], moment="openhouse",
               count=len(invited))
    pixel_save_soon()
    return {"ok": True, "openhouse": openhouse_public(o, spot["seat"])}


def room_openhouse_join(p, spot, data):
    host_seat = data.get("host")
    game = pixel_room.get("game")
    if game and game["phase"] in ("hiding", "playing", "dressing", "runway") and spot["seat"] in game["joined"]:
        return {"error": "You're in a game! Finish it first."}
    o = next((o for o in pixel_room.get("openhouses", []) if o["host"] == host_seat), None)
    if not o:
        return {"error": "That open house has ended."}
    now = time.time()
    if now >= o["until"]:
        openhouse_finish(o, "time")
        return {"error": "That open house has ended."}
    if now >= o["invite_until"] or spot["seat"] not in o["invited"]:
        return {"error": "That invite has ended. Ask a friend to open the door again."}
    if spot["seat"] == o["host"]:
        return {"error": "You're already home!"}
    host_spot = next((s for s in pixel_room["here"].values() if s["seat"] == o["host"]), None)
    if not host_spot or host_spot["loc"] != o["home"]:
        openhouse_finish(o, "left")
        return {"error": "That open house has ended."}
    if spot["loc"] == o["home"]:
        return {"ok": True, "count": openhouse_count(o), "home": o["home"]}
    out = room_home(p, spot, {"seat": o["host"]})       # the same visit path as visiting a friend
    if not out or out.get("error"):
        return out or {"error": "Couldn't go in."}
    if spot["seat"] in o["invited"]:
        o["invited"].remove(spot["seat"])
    if spot["seat"] not in o["ever"]:
        o["ever"].append(spot["seat"])
    count = openhouse_count(o)
    confetti = now - o.get("confetti_at", 0) >= OPENHOUSE_CONFETTI_GAP
    if confetti:
        o["confetti_at"] = now
    room_event("move", loc=o["home"], seat=o["host"], name="wave")     # the host waves each friend in
    room_event("openhouse", loc=o["home"], phase="arrive", host=o["host"], host_name=o["host_name"],
               seat=spot["seat"], guest_name=hang_name(p), count=count, confetti=confetti, x=spot["x"])
    if confetti:               # the ordinary confetti effect, in small doses when a group arrives
        room_event("fx", loc=o["home"], seat=spot["seat"], name="confetti", x=spot["x"])
    return {"ok": True, "count": count, "home": o["home"]}


def room_openhouse_close(p, spot):
    o = next((o for o in pixel_room.get("openhouses", []) if o["host_id"] == p["id"]), None)
    if not o:
        return {"error": "Your open house isn't on."}
    openhouse_finish(o, "closed")
    return {"ok": True}


def room_openhouse(p, spot, data):
    action = data.get("action")
    if action == "start":
        return room_openhouse_start(p, spot)
    if action == "join":
        return room_openhouse_join(p, spot, data)
    if action == "close":
        return room_openhouse_close(p, spot)
    return {"error": "bad"}


def pixel_pal(entry):
    """The drawing that plays this student on stage: the one they chose, or
    their newest, or Pip until they've drawn something."""
    if entry["pal"] == "pip":
        return pixel.PIP
    drawn = [d for d in entry["drawings"] if set(d["frames"][0]) != {"."}]    # a blank page can't act
    return next((d for d in drawn if d["key"] == entry["pal"]), None) or (drawn or [pixel.PIP])[0]


def pixel_stars(entry):
    return sum(sum(map(bool, stars)) for key, stars in entry["solved"].items() if key in pixel.LEVEL_BY_KEY)


def pixel_class_stars():
    return sum(pixel_stars(pixel_entry(q)) for q in players.values() if q.get("pixel") and not q["pixel"].get("admin"))     # 👑 ej's aren't the class's


def pixel_first_open(entry):
    """Index of the first mission without its first star (the last one if all have it)."""
    return next((i for i, key in enumerate(pixel.LEVEL_ORDER) if not (entry["solved"].get(key) or [False])[0]),
                len(pixel.LEVEL_ORDER) - 1)


def pixel_check_blocks(entry, first):
    """Whether the first mission to do waits on a 🔮 Pip's check not yet passed."""
    return not (entry["solved"].get(pixel.LEVEL_ORDER[first]) or [False])[0] \
        and not pixel_class.get("checks_off") and pixel.check_gate(first) \
        and not pixel_check_passed(entry, pixel.LEVEL_ORDER[first])


def pixel_frontier(entry):
    """Index of the furthest mission open: the first without its first star,
    further if the teacher has opened more, or further still if this save has
    reached it before (so inserting a chapter never locks a reached mission)."""
    last = len(pixel.LEVEL_ORDER) - 1
    first = pixel_first_open(entry)
    reached = entry.get("reached")
    at = pixel.LEVEL_ORDER.index(reached) if reached in pixel.LEVEL_ORDER else 0
    if pixel_check_blocks(entry, first) and at < first:      # 🔮 Pip's check opens this one
        first -= 1
    entry["reached"] = pixel.LEVEL_ORDER[max(first, at)]
    # What the teacher opened stays open for this student, but it isn't where they got to.
    given = entry.get("given")
    given = max(pixel.LEVEL_ORDER.index(given) if given in pixel.LEVEL_ORDER else 0, min(pixel_class.get("open", 0), last))
    if given:
        entry["given"] = pixel.LEVEL_ORDER[given]
    return max(first, at, given)


MAP_FRIENDS = 3          # 🗺️ names shown on a chapter of the Missions map; past that, "+ N more"


def map_friends(p):
    """🗺️ Which chapter each classmate got to, for little flags on the Missions map: their names
    only (never a count of missions or an order), no hidden names, nobody shown twice."""
    out = {}
    for q in players.values():
        e = q.get("pixel")
        if not e or q is p or e.get("admin") or e.get("hide_name") or not e.get("solved"):
            continue
        lv = pixel.LEVEL_BY_KEY.get(e.get("reached"))
        if lv:
            out.setdefault(pixel.CHAPTERS[lv["chapter"]]["key"], []).append(pal_name(q))
    return {k: {"names": sorted(v)[:MAP_FRIENDS], "more": max(0, len(v) - MAP_FRIENDS)} for k, v in out.items()}


def pixel_current(entry, frontier):
    """The mission 💻 Keep coding opens: where they reached or just after the furthest they've
    finished. If that one is done (missions added before it are still to do), then the first open
    one without its first star. Missions the teacher opened are there to pick, never where they start."""
    order = pixel.LEVEL_ORDER[:frontier + 1]
    done = [bool((entry["solved"].get(key) or [False])[0]) for key in order]
    at = max([order.index(entry["reached"])] + [i + 1 for i, d in enumerate(done) if d and i + 1 < len(order)])
    if not done[at]:
        return order[at]
    return next((key for key, d in zip(order, done) if not d), order[at])


FREE_SHOWS = 6            # shows a student can keep on the Free stage, besides the one they're making
FREE_FEED_STEPS = 5        # a Free stage show this long goes on the class's list of moments
FREE_FEED_GAP = 300        # seconds, at most once in this long for each student


# ---- 🎟️ Golden tickets (pixel_tickets.py): one for every new mission beyond what the lesson asks ----
def ticket_lesson(p):
    """{"done", "need"} while this student is in 📚 Lesson time (also once they've done enough), else None."""
    lesson = pixel_class.get("lesson")
    if not lesson or p["id"] in lesson["let_go"]:
        return None
    entry = pixel_entry(p)
    own = entry.get("lesson_need")
    if own == 0:
        return None
    now = lesson_of(p)
    if now and "done" in now and "need" in now:
        return now
    return {"done": lesson_work(entry) - lesson["base"].get(p["id"], 0), "need": lesson["need"] if own is None else own}


def ticket_view(p):
    entry = pixel_entry(p)
    return {"have": entry.get("tickets", 0), "shop": pixel_tickets.TICKET_SHOP,
            "to_go": pixel_tickets.ticket_to_go(ticket_lesson(p), pixel_day_kid(p)["missions"])}


def room_ticket_buy(p, key):
    """🎟️ The Ticket booth in the Shop."""
    entry = pixel_entry(p)
    out = pixel_tickets.ticket_buy(entry, key)
    if out.get("ok"):
        pixel_feed_add(f"🎟️ {hang_name(p)} got the {out['name']} with golden tickets!")
        pixel_save_soon()
        out["gifts"] = pixel_owned(entry)
    return out


def extras_of(entry):
    """✨ Which little-used extras this student's page shows (pixel_extras.py)."""
    return pixel_extras.extras_view(entry, pixel_class.get("extras_on"), pixel_firsts(entry) == len(pixel.LEVEL_ORDER))


def pixel_free_open(entry):
    return bool(entry["solved"].get(pixel.FREE_AFTER, [False])[0])


def pixel_free_level(entry):
    """The Free stage, shaped like a mission so the page can open it the same way."""
    upto = pixel.LEVEL_ORDER[pixel_frontier(entry)]
    lv = pixel.FREE
    return {"key": "free", "name": lv["name"], "free": True, "chapter": {"icon": "🎬", "name": "Free stage"},
            "pip": lv["pip"], "job": lv["job"], "goals": [], "best": [], "hints": [],
            "commands": pixel.free_commands(upto), "new": list(pixel.STAGE_TOYS), "chapter_new": list(pixel.STAGE_TOYS),
            "python": sorted({w for x in pixel.LEVELS[:pixel.LEVEL_ORDER.index(upto) + 1] for w in x["python"]}),
            "fresh_python": [], "number": None, "code": entry["free_code"], "coach": [], "build": False,
            "ideas": pixel.FREE_IDEAS, "shows": list(entry["free_shows"]), "shows_max": FREE_SHOWS,
            "remix": {"ask": "", "hint": "", "done": True, "coins": 0}, "fix": None, "guess": None}


def xmas_open(key):
    """🎄 The Christmas mission with this key, while winter is on. None the rest of the year."""
    return pixel.XMAS_BY_KEY.get(key) if isinstance(key, str) and winter() else None


def xmas_view(entry):
    """🎄 The Christmas missions for the page: which are done, and what the next prize is."""
    done = entry.get("xmas", [])
    prizes = sorted((pixel.GIFTS[k]["goal"][1], pixel.GIFTS[k]["name"]) for k in pixel.GOAL_GIFTS if pixel.GIFTS[k]["goal"][0] == "xmas")
    return {"on": winter(), "coins": pixel.XMAS_COINS, "done": len(done), "prizes": [{"at": at, "name": name} for at, name in prizes],
            "missions": [{"key": m["key"], "icon": m["icon"], "name": m["name"], "done": m["key"] in done} for m in pixel.XMAS_MISSIONS]}


def pixel_xmas_level(entry, m):
    """🎄 A Christmas mission, shaped like the Free stage so the page opens it the same way, with its goals on top."""
    view = pixel_free_level(entry)
    done = m["key"] in entry.get("xmas", [])
    view.update(name=m["name"], chapter={"icon": m["icon"], "name": "Christmas"}, pip=m["pip"], job=m["job"], xmas=m["key"],
                goals=[g[0] for g in m["goals"]], best=[done] * len(m["goals"]), hints=["Look at the ☆ lines under the job. Do the first one that has no ★ yet.", m["hint"]],
                commands=pixel.xmas_commands(pixel.LEVEL_ORDER[pixel_frontier(entry)]),
                code=entry.get("xmas_code", {}).get(m["key"]) or m["start"], start=m["start"], ideas=[], shows=[])
    return view


def xmas_won(p, m, out):
    """🎄 Every goal of a Christmas mission met for the first time: coins, and it counts towards the prizes. What it won, or None."""
    entry = pixel_entry(p)
    done = entry.setdefault("xmas", [])
    if not m or out["error"] or not all(out["stars"]) or m["key"] in done:
        return None
    had = set(pixel_owned(entry))
    done.append(m["key"])
    coins = pixel_pay(p, pixel.XMAS_COINS, play=False)
    prizes = [pixel.GIFTS[k]["name"] for k in pixel_owned(entry) if k not in had and pixel.GIFTS[k].get("goal", [""])[0] == "xmas"]
    pixel_feed_add(f"🎄 {hang_name(p)} finished the Christmas mission {m['icon']} {m['name']}!")
    return {"key": m["key"], "coins": coins, "prizes": prizes, "done": len(done), "of": len(pixel.XMAS_MISSIONS)}


def pixel_is_open(entry, key):
    if key == "free":
        return pixel_free_open(entry)
    return key in pixel.LEVEL_ORDER and pixel.LEVEL_ORDER.index(key) <= pixel_frontier(entry)


def pixel_hang_needs(entry):
    """How many missions are left before this student can come to the Hang out.
    None left if the teacher has let them in early."""
    if entry.get("hang_let_in"):
        return 0
    # Missions finished count, even when 🔮 Pip's check stands before the next one: a student who
    # finished all three was told "Finish 1 mission" when what was waiting was the check.
    return max(0, pixel.LEVEL_ORDER.index(pixel.HANG_AFTER) + 1 - max(pixel_frontier(entry), pixel_first_open(entry)))


def pixel_feed_add(text):
    pixel_feed.append({"at": int(time.time()), "text": text})
    del pixel_feed[:-40]


# ---- 📋 Today's recap: light counts for the end of the lesson -------------------
# They live in the class state and are dated by day, like day_jobs, so each new
# day starts at zero. Old saves simply have no "days" key yet.
DAY_KEEP = 7              # days of counters to keep, so the file stays small


def pixel_day_name():
    return time.strftime("%Y-%m-%d", time.localtime(time.time()))


def pixel_day():
    """Today's counters, made when first needed."""
    day = pixel_day_name()
    days = pixel_class.setdefault("days", {})
    got = days.get(day)
    if got is None:
        got = days[day] = {
            "players": [], "kids": {}, "missions": 0, "stars": 0, "chapters": [],
            "first_chapter": {}, "turns": 0, "fixes": 0, "games": {}, "shows": 0,
            "fish": 0, "gems": 0, "drawings": 0, "first_mission": None,
            "first_game": None, "first_show": None, "first_drawing": None, "unlocks": []}
        for old in sorted(days)[:-DAY_KEEP]:
            days.pop(old, None)
    return got


def pixel_day_kid(p):
    """One student's part of today's counts. The first touch is what counts them as playing."""
    day = pixel_day()
    kid = day["kids"].get(p["id"])
    if kid is None:
        kid = day["kids"][p["id"]] = {"stars": 0, "missions": 0, "turns": 0, "fixes": 0,
                                      "games": 0, "shows": 0, "fish": 0, "gems": 0,
                                      "claps": 0, "drawings": 0}
        day["players"].append(p["id"])
    return kid


def pixel_day_touch(p):
    """Count a student as having played today, and save the first time so it isn't lost."""
    fresh = p["id"] not in pixel_day()["kids"]
    pixel_day_kid(p)
    if fresh:
        pixel_save_soon()


def pixel_badge(p, key, earned=None):
    entry = pixel_entry(p)
    if key in entry["badges"]:
        return
    entry["badges"].append(key)
    icon, name, how = PIXEL_BADGES[key]
    pixel_feed_add(f"{icon} {hang_name(p)} earned {name}")
    if earned is not None:
        earned.append({"icon": icon, "name": name, "how": how})


def pixel_move_public(entry):
    move = entry["move"]
    return {k: move[k] for k in ("title", "loop", "big", "actions")} if move else None


def pixel_progress(entry):
    """The counts that goal gifts are waiting on."""
    return {"gems": len(entry["found"]), "fish": len(entry["fish"]), "friends": len(entry["friends"]),
            "stars": pixel_stars(entry), "rounds": sum(entry.get("play_rounds", {}).values()), "chests": entry["chest_count"],
            "presents": entry["present_count"], "snowballs": entry["snowballs"], "pets": len({pet["kind"] for pet in entry["pets"]}),
            # 🏅 and what coding wins (pixel_items.CODE_GOALS). Lines are only looked up here, never saved: pixel_record does that.
            "lines": entry["lines"] if "lines" in entry else pixel_lines(dict(entry)), "memory": entry.get("memory", 0),
            "remixed": sum(k in pixel.LEVEL_BY_KEY for k in entry["remixed"]), "fixed": sum(k in pixel.LEVEL_BY_KEY for k in entry["fixed"]),
            "mastered": sum(pixel_mastered(entry, k) for k in entry["remixed"] if k in pixel.LEVEL_BY_KEY),
            "bolt": entry["bolt"].get("xp", 0), "shakes": entry["shake_count"], "crystals": len(entry["crystals"]),
            "bugs": len(entry.get("bugs", {})), "doors": len(entry.get("doors", [])), "xmas": len(entry.get("xmas", []))}


def pixel_owned(entry):
    have = pixel_progress(entry)
    return (list(entry["gifts"]) + [r["key"] for r in hang_earned() if r["kind"] == "gift"]
            + [k for k in pixel.GOAL_GIFTS if have[pixel.GIFTS[k]["goal"][0]] >= pixel.GIFTS[k]["goal"][1]]
            + [k for k in pixel.LEVEL_GIFTS if pixel.pal_level(entry["earned"])[0] >= pixel.GIFTS[k]["level"]])


def pixel_prizes(p):
    """Hands over the things for a home that the ⭐ Level road and the 🧩 furniture sets have won.
    Returns the keys that are new."""
    entry = pixel_entry(p)
    won = pixel.road_prizes(pixel.pal_level(entry["earned"])[0]) + pixel.set_prizes(entry["stuff"])
    new = [key for key in won if key not in entry["stuff"]]
    if new:
        entry["stuff"] += new
        for key in new:
            if pixel.FURNITURE.get(key, {}).get("set_prize"):
                row = pixel_items.SETS[pixel.FURNITURE[key]["set_prize"]]
                pixel_feed_add(f"{row['icon']} {hang_name(p)} finished the {row['name']} set and won a {pixel.FURNITURE[key]['name'].lower()}!")
        pixel_save_soon()
    return new


def prize_hello(entry):
    """🎁 What coding had already won a student before the prizes came, the best first, for a card they see once."""
    if entry.get("prize_hello"):
        return []
    won = [k for k in pixel_owned(entry) if pixel.GIFTS[k].get("level") or (pixel.GIFTS[k].get("goal") or [""])[0] in pixel_items.CODE_GOALS]
    if not won:
        entry["prize_hello"] = True       # nothing to show: everything from now on gets its own card
    show = ("ride", "back", "hat", "face", "sparkle")
    return sorted(won, key=lambda k: (show.index(pixel.GIFTS[k]["slot"]), -(pixel.GIFTS[k].get("level") or pixel.GIFTS[k]["goal"][1])))


def pixel_bought_anything(entry):
    """Whether this student has ever bought in the Shop (or made a Wear-my-drawing).
    Box gifts, goal gifts, home prizes and the walls a room comes with are not in
    the Shop, so they don't count as buying."""
    if entry.get("mywear"):
        return True
    if any(key in pixel.SHOP for key in entry["stuff"]):
        return True
    return any(key in pixel.SHOP and pixel.SHOP[key]["kind"] == "wear" for key in entry["gifts"])


def pixel_shop_nudge(entry):
    """The gentle 'you can buy something' line: enough coins for the cheapest
    thing in the Shop, and nothing bought yet. It stops for good after a buy."""
    return not pixel_bought_anything(entry) and entry["coins"] >= pixel.SHOP_CHEAPEST


def pixel_state(p):
    entry = pixel_entry(p)
    party_eggs_sync(entry)
    pixel_prizes(p)
    pixel_day_touch(p)
    frontier = pixel_frontier(entry)
    return {"you": {"name": p["name"], "admin": bool(entry.get("admin"))}, "news": int(entry.get("news", 0) >= pixel.NEWS), "lv": pixel_level_view(entry), "prize_hello": prize_hello(entry),
            "lesson": lesson_of(p), "magic": magic_view(entry), "park": park_view(p), "extras": extras_of(entry), "tickets": ticket_view(p), "postcards": postcard_view(p),
            "pay": [pixel.COINS_FIRST, pixel.COINS_STAR], "play_more": pixel.PLAY_PER_MISSION, "quiz_left": pixel_quiz_left(p), "check": pixel_check_due(entry), "master_coins": pixel.MASTER_COINS,
            "drawings": list(entry["drawings"]), "pal": pixel_pal(entry)["key"], "pip": pixel.PIP,
            "max_drawings": pixel.MAX_DRAWINGS, "max_frames": pixel.MAX_FRAMES,
            "poses": pixel.POSE_NAMES,
            "belt": belt_view(entry), "belts": pixel.BELTS,
            "friends": map_friends(p), "class_missions": kid_missions_view(p), "easy_read": bool(entry.get("easy_read")), "pace": entry.get("speed", ""), "today_idea": today_idea_view(entry), "team_goal": team_goal_view(), "show_offs": list(entry.get("show_offs", [])), "xmas": xmas_view(entry), "show_off_coins": pixel.SHOW_OFF_COINS,
            "chapters": [dict(ch, learn=pixel.CHAPTER_LEARN.get(ch["key"], ""), show_off=pixel.SHOW_OFF[ch["key"]][0], egg=pixel.CHAPTER_EGGS.get(ch["key"]),
                              arcade=any(lv["key"] in pixel.ARCADE_WON_AT for lv in pixel.LEVELS if lv["chapter"] == i), levels=[
                {"key": lv["key"], "name": lv["name"],
                 "stars": entry["solved"].get(lv["key"], [False] * 3),
                 "remixed": lv["key"] in entry["remixed"],
                 "fixed": lv["key"] in entry["fixed"] if lv["fix"] else None,
                 "open": pixel.LEVEL_ORDER.index(lv["key"]) <= frontier}
                for lv in pixel.LEVELS if lv["chapter"] == i]) for i, ch in enumerate(pixel.CHAPTERS)],
            "current": pixel_current(entry, frontier), "free_open": pixel_free_open(entry), "arcade": {"open": arcade_open(entry), "play": arcade_can_play(entry), "needs": arcade_needs(entry)},
            "stars": pixel_stars(entry), "max_stars": 3 * len(pixel.LEVELS),
            "badges": [dict(zip(("icon", "name", "how"), b), key=k, got=k in entry["badges"])
                       for k, b in PIXEL_BADGES.items()],
            "kit": {"scenes": list(pixel.SCENES), "sounds": list(pixel.SOUNDS),
                    "friends": list(pixel.FRIENDS), "props": list(pixel.PROPS)},
            "class_stars": pixel_class_stars(), "room_words": pixel.ROOM_WORDS,
            "bugs": entry.get("bugs", {}), "bug_cards": pixel_bugs.cards(), "checkin": checkin_today(entry), "checkin_off": bool(pixel_class.get("checkin_off")), "symbol_best": entry.get("symbol_best", 0), "typo_words": typo_words_top(), "made_bug": made_view(p), "make_after": pixel_bugs.MAKE_AFTER,
            "hang": {"needs": pixel_hang_needs(entry), "shut": hang_shut(entry), "tab_steps": HANG_TABS, "gifts": pixel_owned(entry), "catalog": pixel.GIFTS,
                     "wear": entry["wear"], "friends": entry["friends"], "kind_given": kind_given(p), "kind_words": pixel.KIND_WORDS, "thanks": entry.get("thanks", [])[-8:][::-1], "progress": pixel_progress(entry), "buddies": bool(entry.get("buddies_on")), "hide_name": bool(entry.get("hide_name")), "nick": entry.get("nick", ""), "move": pixel_move_public(entry), "codebar": codebar_view(entry),
                     "card": entry.get("card"), "card_code": entry.get("card_code") or CARD_START, "card_open": card_open(entry), "card_near": bool(entry["solved"].get("g3", [False])[0]),
                     "found": [k for k in entry["found"] if k in pixel.HANG_FINDS], "gems": len(pixel.HANG_FINDS), "place_max": pixel.PLACED_EACH, "chests": chests_view(entry),
                     "free_show": bool((entry["free_code"] or "").strip() or entry["free_shows"]),
                     "names": pixel.MOVE_NAMES, "coins": entry["coins"], "shop": pixel.SHOP, "stuff": entry["stuff"],
                     "furniture": pixel.FURNITURE, "walls": pixel.HOME_WALLS, "floors": pixel.HOME_FLOORS,
                     "rooms": dict(pixel.HOME_ROOMS, r_treetop=pixel.TREETOP), "levels": pixel.HOME_LEVELS, "item_max": pixel_cap(entry, "items")[0], "bag_more": pixel_cap(entry, "items")[1], "copy_max": pixel_cap(entry, "copies")[0], "copy_more": pixel_cap(entry, "copies")[1],
                     "fish": entry["fish"], "fish_book": pixel.FISH, "mystery_price": pixel.MYSTERY_PRICE,
                     "isle": {"parts": pixel_island.PARTS, "sizes": pixel_island.SIZES, "creatures": pixel_island.CREATURES,
                              "habitats": pixel_island.HABITATS, "levels": pixel_island.LEVELS, "show_max": pixel_island.SHOW_MAX,
                              "house_x": pixel_island.HOUSE_X, "dock_x": pixel_island.DOCK_X, "shell_x": pixel_island.SHELL_X,
                              "walls": pixel_island.HOUSE_WALLS, "roofs": pixel_island.HOUSE_ROOFS, "doors": pixel_island.HOUSE_DOORS,
                              "looks": pixel_island.LOOKS, "look_parts": pixel_island.LOOK_PARTS, "part_paints": pixel_island.PART_PAINTS,
                              "bottle": pixel_island.BOTTLE_AT, "name_ideas": pixel_island.NAME_IDEAS, "name_max": pixel.MADE_NAME_MAX,
                              "bottle_coins": pixel_island.BOTTLE_COINS},
                     "mystery_left": len(set(pixel.BOX_GIFTS) - set(pixel_owned(entry))), "art_max": pixel_cap(entry, "art")[0],
                     "things": entry["things"], "thing_usage": {c: "pose(2)" if c == "pose" else pixel.USAGE[c] for c in pixel.THING_COMMANDS if c in pixel.USAGE},
                     "thing_start": pixel.THING_START,
                     "mywear": entry["mywear"], "my_wear_price": pixel.MY_WEAR_PRICE, "my_wear_max": pixel.MY_WEAR_MAX,
                     "made": entry["made"], "holding": entry["holding"], "made_kinds": pixel.MADE_KINDS, "made_names": pixel.MADE_NAMES,
                     "made_max": pixel_cap(entry, "bag")[0], "made_grid": pixel.MADE_GRID, "made_grids": list(pixel.MADE_GRIDS), "made_name_max": pixel.MADE_NAME_MAX, "made_colours": pixel.PAINT_COLOURS, "made_inks": pixel.PAINT_INKS, "give_near": pixel.GIVE_NEAR,
                     "designs": entry["designs"], "copy_price": pixel.MADE_COPY_PRICE,
                     "market_prices": pixel.MARKET_PRICES, "market_each": pixel.MARKET_EACH,
                     "market_min": pixel.MARKET_MIN, "market_max": pixel.MARKET_MAX,
                     "stall_awnings": pixel.STALL_AWNINGS, "stall_decos": pixel.STALL_DECOS, "stall_deco_doors": pixel.STALL_DECO_DOORS, "stall_sign_max": pixel.STALL_SIGN_MAX,
                     "road": pixel_items.LEVEL_ROAD, "sets": {key: dict(row, pieces=list(row["pieces"])) for key, row in pixel_items.SETS.items()}, "code_goals": pixel_items.CODE_GOALS,
                     "fancy": pixel.FANCY_PRICE, "winter": winter_view(entry), "wild": wild_view(p),
                     "pets": entry["pets"], "pet_out": entry["pet_out"], "eggs": entry["eggs"], "berries": pet_berries(entry), "riding": entry["pet_ride"], "grow": pixel_magic.PET_GROW, "pet_kinds": pixel.PETS,
                     "egg_kinds": pixel.EGGS, "pet_names": pixel.PET_NAMES, "pet_warm": pixel.PET_WARM,
                     "pet_steps": pixel.PET_LOVE_STEPS, "collars": entry["collars"], "collar_kinds": pixel.PET_COLLARS, "chapter_eggs": pixel.CHAPTER_EGGS, "pet_love_day": pixel.PET_LOVE_DAY, "today": pixel_day_name(), "daily": daily_view(entry), "wish": entry.get("wish"),
                     "shop_nudge": pixel_shop_nudge(entry),
                     "paints": pixel.FURN_PAINTS, "sizes": pixel.FURN_SIZES, "dig": {"finds": pixel.DIG_FINDS, "day": pixel.DIG_DAY}, "secret_max": pixel.SECRET_MAX,
                     "paintings": paintings_out(p), "paint": paint_kit(entry),
                     "prop_last": bool(entry.get("prop_last")),
                     "prop_ideas": {place: [{"key": i["key"], "name": i["name"], "pal": pixel_prop.outline(i)} for i in ideas]
                                    for place, ideas in pixel_prop.IDEAS.items()}}}


def pixel_level(entry, key):
    if key == "free":
        return pixel_free_level(entry)
    lv = pixel.LEVEL_BY_KEY[key]
    ch = pixel.CHAPTERS[lv["chapter"]]
    return {"key": key, "name": lv["name"], "chapter": ch, "pip": lv["pip"], "job": lv["job"],
            "goals": [g[0] for g in lv["goals"]], "best": entry["solved"].get(key, [False] * 3),
            "hints": lv["hints"], "commands": pixel.commands_for(key), "new": lv["adds"],
            "chapter_new": [c for x in pixel.LEVELS if x["chapter"] == lv["chapter"] for c in x["adds"]],
            "python": sorted({w for x in pixel.LEVELS[:pixel.LEVEL_ORDER.index(key) + 1] for w in x["python"]}),
            "fresh_python": lv["python"], "number": lv["chapter"],
            "code": entry["code"].get(key, ""), "coach": lv["coach"], "build": lv.get("build", False),
            "own": not lv.get("build") and entry.get("speed") != "gentle" and (lv.get("own", False) or entry.get("speed") == "fast"),     # 🧭
            "ease": pixel_ease(entry, key), "try_first": None, "pick": None, "grasp": False, **pixel_meaning(entry, key),
            "remix": {"ask": lv["remix"][0], "hint": lv["remix"][2], "done": key in entry["remixed"],
                      "coins": pixel.REMIX_COINS},
            "fix": None if not lv["fix"] else
                   {"ask": lv["fix"][0], "code": lv["fix"][1], "hint": lv["fix"][3], "done": key in entry["fixed"],
                    "where": pixel_fix_lines(key),
                    "coins": pixel.FIX_COINS},
            "guess": None if not lv["guess"] or key in entry["guessed"] else
                     {"ask": lv["guess"][0], "choices": lv["guess"][1], "coins": pixel.GUESS_COINS}}


def checkin_today(entry):
    """💛 The feeling this student tapped today, or None."""
    c = entry.get("checkin") or {}
    return c.get("feel") if c.get("day") == pixel_day_name() else None


def bug_catch(p, kind, rewards, earned, count=True):
    """🫙 Put a caught bug in the student's jar, and say so on the win line. A first of its kind tells the projector.
    Away from missions (which count their own), it's a bug squashed for 📋 Today's recap too."""
    if not kind:
        return
    if count:
        day, kid = pixel_day(), pixel_day_kid(p)
        day["squashed"] = day.get("squashed", 0) + 1
        kid["squashed"] = kid.get("squashed", 0) + 1
    caught = pixel_bugs.catch(pixel_entry(p), kind)
    rewards["bug"] = caught
    if caught["new"] and pixel_bugs.FEED_NEW:
        pixel_feed_add(f"{caught['emoji']} {hang_name(p)} caught a {caught['name']}!")
    if caught["kinds"] >= pixel_bugs.BADGE_KINDS:
        pixel_badge(p, "bugjar", earned)


def wild_today(p):
    """🐞 This student's wild bugs for today, made once a day so they stay put."""
    entry, today = pixel_entry(p), pixel_day_name()
    w = entry.get("wild")
    if not w or w.get("day") != today or not w["bugs"]:          # none yet: a first mission today brings some
        known = max((pixel.LEVEL_BY_KEY[k]["chapter"] for k, stars in entry["solved"].items()
                     if k in pixel.LEVEL_BY_KEY and (stars or [False])[0]), default=-1)
        bugs = pixel_bugs.wild_on(today, p["id"], known, hang_places(), entry.get("bugs", {})) if known >= 0 else []
        made = [m for m in pixel_class.get("made_bugs", []) if m["pid"] != p["id"] and m["needs"] <= known]
        if bugs and made:           # 🛠️ and one a classmate made, at their level
            rng = random.Random(f"made {today} {p['id']}")
            m, spot = rng.choice(made), rng.choice(bugs)
            bugs.append({"place": spot["place"], "x": (spot["x"] + 120) % 260 + 30, "deep": round(rng.uniform(.4, .92), 2),
                         "kind": m["kind"], "n": None, "made": m["id"]})
        entry["wild"] = w = {"day": today, "bugs": bugs, "caught": [], "misses": {}}
    return w


def made_bug(key):
    return next((m for m in pixel_class.get("made_bugs", []) if m["id"] == key), None)


def wild_puzzle(bug):
    """(needs, lines, bad, fix, wrong, goal, maker's name or None) for one of a student's wild bugs, or None if it's gone."""
    if bug.get("made") is not None:
        m = made_bug(bug["made"])
        return m and (m["needs"], m["lines"], m["bad"], m["fix"], m["wrong"], None, m["by"])
    return (*pixel_bugs.PUZZLES[bug["kind"]][bug["n"]], None)


def bug_make(p, data):
    """🛠️ A student's own bug for the class, checked and kept (one each: a new one takes the old one's place)."""
    entry = pixel_entry(p)
    if len(entry.get("bugs", {})) < pixel_bugs.MAKE_AFTER:
        return {"error": f"Catch {pixel_bugs.MAKE_AFTER} kinds of bug first, then you can make one."}
    made, why = pixel_bugs.make_check(data.get("lines"), data.get("bad"), data.get("broken"),
                                      lambda code: pixel.perform(code), pixel.made_name_ok)
    if why:
        return {"error": why}
    bugs = [m for m in pixel_class.get("made_bugs", []) if m["pid"] != p["id"]]
    n = pixel_class.get("made_n", 0) + 1
    pixel_class["made_n"] = n
    mine = dict(made, id=n, pid=p["id"], by=hang_name(p), at=int(time.time()), caught=0)
    pixel_class["made_bugs"] = (bugs + [mine])[-pixel_bugs.MADE_MAX:]
    card = pixel_bugs.card(made["kind"])
    pixel_feed_add(f"🛠️ {hang_name(p)} made a {card['name']} for the class to catch!")
    pixel_save_soon()
    return {"ok": True, "made": made_view(p)}


def made_view(p):
    m = next((m for m in pixel_class.get("made_bugs", []) if m["pid"] == p["id"]), None)
    return m and dict({k: m[k] for k in ("lines", "bad", "fix", "kind", "caught")}, **{k: pixel_bugs.card(m["kind"])[k] for k in ("emoji", "name")})


def wild_view(p):
    w = wild_today(p)
    out = []
    for i, b in enumerate(w["bugs"]):
        pz = wild_puzzle(b)
        if b["place"] not in hang_places() or not pz:
            continue
        out.append(dict(b, **{k: pixel_bugs.card(b["kind"])[k] for k in ("emoji", "name", "what")},
                        lines=pz[1], goal=pz[5], by=pz[6], i=i, caught=i in w["caught"]))
    return out


def room_bugwild(p, spot, data):
    """🐞 Tap the line a wild bug is hiding on, then pick the fix, and it goes in the jar."""
    w, i = wild_today(p), data.get("i")
    if spot["loc"] or not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(w["bugs"]):
        return {"error": "bad"}
    bug = w["bugs"][i]
    if bug["place"] not in hang_places():
        return {"error": "bad"}
    if abs(spot["x"] - (hang_places().index(bug["place"]) * pixel.PLACE_W + bug["x"])) > 60:
        return {"error": "Walk to the bug first!"}
    if i in w["caught"]:
        return {"ok": True, "caught": True}
    pz = wild_puzzle(bug)
    if not pz:
        return {"error": "That bug flew away!"}
    needs, lines, bad, fix, wrong, goal, by = pz
    card, line = pixel_bugs.card(bug["kind"]), data.get("line")
    if line != bad:
        w["misses"][str(i)] = w["misses"].get(str(i), 0) + 1
        more = {"where": bad} if w["misses"][str(i)] >= pixel_bugs.WILD_SHOW_AFTER else {}
        return dict(more, ok=True, right=False, hint=f"Not that line. {card['what']}")
    fixes = [fix, wrong] if random.Random(f"{w['day']} {p['id']} {i}").random() < .5 else [wrong, fix]
    if data.get("fix") is None:
        return {"ok": True, "right": True, "fixes": fixes}
    if data.get("fix") != fix:
        return {"ok": True, "right": True, "fixes": fixes, "wrong_fix": True, "hint": f"Not that fix. {card['fix']}"}
    w["caught"].append(i)
    reply, earned = {}, []
    bug_catch(p, bug["kind"], reply, earned)
    reply["paid"] = pixel_pay(p, pixel_bugs.WILD_COINS, play=False)
    m = made_bug(bug["made"]) if bug.get("made") is not None else None
    if m:                       # 🛠️ its maker hears about it, and gets a little something
        m["caught"] += 1
        if m["pid"] in players:
            pixel_pay(players[m["pid"]], pixel_bugs.MADE_CAUGHT_COINS, play=False)
        pixel_feed_add(f"🛠️ {hang_name(p)} caught {m['by']}'s bug!")
    power_charge(p, "tinker")
    room_event("fx", loc=0, seat=spot["seat"], name="stars", x=spot["x"])
    if len(w["caught"]) == len(w["bugs"]):
        pixel_feed_add(f"🫙 {hang_name(p)} caught every wild bug today!")
    pixel_save_soon()
    return dict(reply, ok=True, right=True, caught=True, badges=earned, left=len(w["bugs"]) - len(w["caught"]))


# ---- 🐞 Bug swarm: the teacher sets one loose, and the class catches it together ----------------------
def swarm_now():
    """The swarm in the Hang out now, or None. One that ran out of time flies away."""
    sw = pixel_room.get("swarm")
    if sw and time.time() > sw["until"] and not sw.get("done"):
        pixel_room["swarm"] = None
        room_event("swarm", loc=0, swarm=None, gone=True, caught=len(sw["caught"]))
        return None
    return sw


def swarm_view():
    sw = swarm_now()
    if not sw:
        return None
    return {"id": sw["id"], "left": max(0, int(sw["until"] - time.time())), "of": len(sw["bugs"]), "caught": len(sw["caught"]),
            "done": bool(sw.get("done")),
            "bugs": [dict(b, **{k: pixel_bugs.card(b["kind"])[k] for k in ("emoji", "name", "what")})
                     for b in sw["bugs"] if b["id"] not in sw["caught"]]}


def swarm_start():
    students = sum(1 for s in pixel_room["here"].values() if not s["loc"])
    n = pixel_room.get("swarm_n", 0) + 1
    pixel_room["swarm_n"] = n
    pixel_room["swarm"] = {"id": n, "until": time.time() + pixel_bugs.SWARM_SECONDS, "caught": {}, "by": {},
                           "bugs": pixel_bugs.swarm_make(f"swarm {pixel_day_name()} {n}", hang_places(), students)}
    room_event("swarm", loc=0, swarm=swarm_view(), started=True, moment="swarm")
    pixel_feed_add(f"🐞 A BUG SWARM! Catch {len(pixel_room['swarm']['bugs'])} bugs together!")
    return pixel_room["swarm"]


def room_swarm(p, spot, data):
    """🐞 One student's go at one swarm bug: no line yet shows its code, then the line, then the fix."""
    sw = swarm_now()
    j = data.get("bug")
    if not sw or sw.get("done"):
        return {"error": "The swarm has gone!"}
    bug = next((b for b in sw["bugs"] if b["id"] == j), None)
    if spot["loc"] or not bug or bug["place"] not in hang_places():
        return {"error": "bad"}
    if j in sw["caught"]:
        return {"ok": True, "taken": sw["caught"][j]}
    if abs(spot["x"] - (hang_places().index(bug["place"]) * pixel.PLACE_W + bug["x"])) > 60:
        return {"error": "Walk to the bug first!"}
    entry = pixel_entry(p)
    known = max((pixel.LEVEL_BY_KEY[k]["chapter"] for k, stars in entry["solved"].items()
                 if k in pixel.LEVEL_BY_KEY and (stars or [False])[0]), default=-1)
    n = pixel_bugs.swarm_puzzle(bug["kind"], known, f"{sw['id']} {j} {p['id']}")
    needs, lines, bad, fix, wrong, goal = pixel_bugs.PUZZLES[bug["kind"]][n]
    card, line = pixel_bugs.card(bug["kind"]), data.get("line")
    if line is None:
        return dict(pixel_bugs.puzzle_public(bug["kind"], n), ok=True)
    tries = sw.setdefault("tries", {}).setdefault(f"{p['id']} {j}", 0)
    if line != bad:
        sw["tries"][f"{p['id']} {j}"] = tries + 1
        more = {"where": bad} if tries + 1 >= pixel_bugs.WILD_SHOW_AFTER else {}
        return dict(more, ok=True, right=False, hint=f"Not that line. {card['what']}")
    fixes = [fix, wrong] if random.Random(f"{sw['id']} {j} {p['id']}").random() < .5 else [wrong, fix]
    if data.get("fix") is None:
        return {"ok": True, "right": True, "fixes": fixes}
    if data.get("fix") != fix:
        return {"ok": True, "right": True, "fixes": fixes, "wrong_fix": True, "hint": f"Not that fix. {card['fix']}"}
    sw["caught"][j] = hang_name(p)
    sw["by"][p["id"]] = sw["by"].get(p["id"], 0) + 1
    reply, earned = {}, []
    bug_catch(p, bug["kind"], reply, earned)
    reply["paid"] = pixel_pay(p, pixel_bugs.SWARM_COINS, play=False)
    power_charge(p, "tinker")
    room_event("swarm", loc=0, swarm=swarm_view(), got=j, by=hang_name(p), seat=spot["seat"])
    if len(sw["caught"]) == len(sw["bugs"]):
        sw["done"] = True
        sw["until"] = time.time() + 20                 # the cheering stays a little, then it's gone
        for pid in sw["by"]:
            if pid in players:
                pixel_pay(players[pid], pixel_bugs.SWARM_BONUS, play=False)
        hang_fill(pixel.MISSION_POINTS)
        pixel_feed_add(f"🫙 The class caught the whole bug swarm! {len(sw['by'])} bug catchers!")
        room_event("swarm", loc=0, swarm=swarm_view(), done=True, moment="swarm", catchers=len(sw["by"]))
        reply["done"] = True
    pixel_save_soon()
    return dict(reply, ok=True, right=True, caught=True, badges=earned)


def bug_named(out):
    """The bug a red message is, so the page can name it under the message."""
    kind = pixel_bugs.kind(out.get("error"))
    return pixel_bugs.card(kind) if kind else None


@functools.lru_cache(None)
def fix_is_sneaky(key):
    """A Fix it whose code runs with no red message: the bug only shows in what the pal does."""
    lv = pixel.LEVEL_BY_KEY[key]
    return bool(lv["fix"]) and not pixel.run_level(lv, lv["fix"][1], pixel.PIP)["error"]


def pixel_lines(entry):
    """💻 Lines of code written in missions so far. Older saves start from the code they kept."""
    if "lines" not in entry:
        entry["lines"] = sum(pixel.code_lines(code) for key, code in entry["code"].items()
                             if key in pixel.LEVEL_BY_KEY and (entry["solved"].get(key) or [False])[0])
    return entry["lines"]


def pixel_mastered(entry, key):
    """💎 A mission is mastered with all 3 stars, its Your turn and its Fix it (if it has one)."""
    lv = pixel.LEVEL_BY_KEY[key]
    return (all(entry["solved"].get(key) or [False]) and key in entry["remixed"]
            and (not lv["fix"] or key in entry["fixed"]))


def pixel_ease_raw(entry, key):
    """pixel.ease_steps for this student: 0 marks a kind of line they haven't typed before."""
    if pixel_class.get("memory_off"):
        return [0] * len(pixel.LEVEL_BY_KEY[key]["coach"])
    finished = [k for k, stars in entry["solved"].items() if (stars or [False])[0]]
    return pixel.ease_steps(key, finished, entry["ease"])


def pixel_ease(entry, key):
    """🪜 The step each line of this mission's guide starts at: 1 is the whole line to look at, 3 is
    from memory. Nobody types key by key any more: a new kind of line starts at 1, and so does every
    line when the teacher turns easing off, or for a 🐢 gentle student."""
    if entry.get("speed") == "gentle":
        return [1] * len(pixel.LEVEL_BY_KEY[key]["coach"])
    return [max(1, s) for s in pixel_ease_raw(entry, key)]


def speed_hint(entry):
    """🧭 Pixel Pals' suggestion for the teacher, from their last few finished missions: "gentle" when
    they miss a lot, "fast" when they hardly miss and make 💎s, or "" (nothing to say yet)."""
    done = [k for k in pixel.LEVEL_ORDER if (entry["solved"].get(k) or [False])[0]][-pixel.PACE_LOOK:]
    if len(done) < pixel.PACE_LOOK:
        return ""
    misses = sum(entry["misses"].get(k, 0) for k in done) / len(done)
    if misses >= 3:
        return "gentle"
    if misses <= .5 and sum(pixel_mastered(entry, k) for k in done) >= pixel.PACE_LOOK // 2:
        return "fast"
    return ""


def pixel_meaning(entry, key):
    """💡 👀 Try it first and 🤔 Which line?: only on the way to a first finish, and only when the teacher has them on."""
    if pixel_class.get("grasp_off") or (entry["solved"].get(key) or [False])[0]:
        return {}
    return {"grasp": True, "try_first": pixel_grasp.try_card(key), "pick": pixel_grasp.pick_for(key, pixel_ease_raw(entry, key))}


def pixel_grasp_note(entry, key, what, right):
    """Keep the first answer only: it's what the student thought before anything was explained."""
    entry["grasp"].setdefault(key, {}).setdefault(what, bool(right))


def pixel_grasp_row(entry):
    """For the teacher: [meaning questions right first time, asked, the missions with a wrong one]."""
    asked = [(k, right) for k in pixel.LEVEL_ORDER for right in entry["grasp"].get(k, {}).values()]
    return [sum(right for _, right in asked), len(asked), list(dict.fromkeys(pixel.LEVEL_BY_KEY[k]["name"] for k, right in asked if not right))]


def pixel_grasp_class():
    """For the teacher: ideas worth going over together, hardest first. [mission, wrong, asked]; no names."""
    out = []
    for k in pixel.LEVEL_ORDER:
        tries = [all(g.values()) for q in players.values() if q.get("pixel") for g in [pixel_entry(q)["grasp"].get(k)] if g]
        if tries.count(False) >= 2:
            out.append([pixel.LEVEL_BY_KEY[k]["name"], tries.count(False), len(tries)])
    return sorted(out, key=lambda row: -row[1] / row[2])[:4]


@functools.lru_cache(None)
def pixel_fix_lines(key):
    return pixel.fix_lines(key)


TYPO_SEEN = re.compile(r"I don't know '\w+'\. Did you mean\s+(\w+)\(")


def typo_count(p, out):
    """🔤 A run stopped on a misspelt command: count the real word once per student a day."""
    m = TYPO_SEEN.search(out.get("error") or "")
    if m and m[1] in (*pixel.COMMANDS, *pixel.SENSORS, *pixel.HELPERS, "range"):         # not their own def names
        pixel_class.setdefault("typo_words", {}).setdefault(m[1], {})[p["id"]] = pixel_day_name()


def typo_words_top(n=6):
    """🔤 The commands the most students have misspelt in the last 14 days, most first."""
    since = time.strftime("%Y-%m-%d", time.localtime(time.time() - 13 * 86400))
    counts = {w: sum(1 for d in by.values() if d >= since) for w, by in pixel_class.get("typo_words", {}).items()}
    return [w for w in sorted(counts, key=lambda w: (-counts[w], w)) if counts[w]][:n]


def pixel_record(p, key, code, out, guess=None, fixing=False, eased=None):
    """Keep a mission run: the best stars, any badges, and on a first finish
    a gift, some of the class's party meter, and maybe the Hang out."""
    entry = pixel_entry(p)
    earned = []
    entry["active"] = int(time.time())
    day, kid = pixel_day(), pixel_day_kid(p)
    entry["runs"][key] = entry["runs"].get(key, 0) + 1
    before = pixel_stars(entry)
    needed = pixel_hang_needs(entry)
    steps = pixel_ease(entry, key)
    eased = pixel.ease_clean(steps, eased)
    old = entry["solved"].get(key, [False] * 3)
    was_mastered = pixel_mastered(entry, key)
    had_prizes, had_magic, had_belt = set(pixel_owned(entry)), magic_won(entry), belt_view(entry)["have"]
    shut_before = hang_shut(entry)
    entry["solved"][key] = [a or b for a, b in zip(old, out["stars"])]
    entry["code"][key] = code
    rewards = {}
    if entry["last_error"] and not out["error"]:      # 🐞 an error, then code that runs: a bug squashed, for the recap
        day["squashed"] = day.get("squashed", 0) + 1
        kid["squashed"] = kid.get("squashed", 0) + 1
        bug_catch(p, pixel_bugs.kind(entry["last_error"]), rewards, earned, count=False)
    entry["last_error"] = out["error"] or ""
    entry["last_key"] = key                         # which mission that last problem was on, for 👀 Look
    entry["last_line"] = (code.split("\n")[out["line"] - 1].strip()[:80] if out["error"] and isinstance(out.get("line"), int) and 0 < out["line"] <= code.count("\n") + 1 else "")
    first = out["stars"][0] and not old[0]
    rewards["first"] = bool(first)
    if not out["stars"][0]:
        entry["misses"][key] = entry["misses"].get(key, 0) + 1
        kid.setdefault("miss", {})[key] = kid.get("miss", {}).get(key, 0) + 1      # ⏱️ kept for the day: the count above empties at a win
    else:
        entry["misses"].pop(key, None)
        pixel.ease_after(key, steps, eased, entry["ease"])
        pixel_badge(p, "first", earned)
        if pixel.LEVEL_BY_KEY[key]["chapter"] >= 1 and "for i in" in code:
            pixel_badge(p, "loop", earned)
    if first:
        entry.setdefault("finished_on", {})[key] = pixel_day_name()       # 🔁 so Pip's Quiz knows which ideas are old
        pixel_feed_add(f"⭐ {hang_name(p)} finished {pixel.LEVEL_BY_KEY[key]['name']}")
        day["missions"] += 1
        kid["missions"] += 1
        monster_hit(p, rewards)
        day["lines"] = day.get("lines", 0) + pixel.code_lines(code)     # 📝 lines of working Python, for the projector
        if day["first_mission"] is None:
            day["first_mission"] = {"pid": p["id"], "name": pixel.LEVEL_BY_KEY[key]["name"]}
        chapter = pixel.LEVEL_BY_KEY[key]["chapter"]
        reached_before = any(k != key and k in pixel.LEVEL_BY_KEY
                             and pixel.LEVEL_BY_KEY[k]["chapter"] == chapter
                             and (stars or [False])[0]
                             for k, stars in entry["solved"].items())
        if not reached_before:
            ch = pixel.CHAPTERS[chapter]
            if ch["key"] not in day["chapters"]:
                day["chapters"].append(ch["key"])
            day["first_chapter"].setdefault(ch["key"], p["id"])
        # 🪜 Lines typed without the keys on the way to a first finish, and how many of them from memory.
        typed = [done for done in eased if done]
        if typed:
            rewards["typed"], rewards["typed_coins"] = len(typed), sum(typed)
        if pixel.EASE_TOP in typed:
            rewards["memory"] = typed.count(pixel.EASE_TOP)
            entry["memory"] = entry.get("memory", 0) + rewards["memory"]
            kid["memory"] = kid.get("memory", 0) + rewards["memory"]
            day["memory"] = day.get("memory", 0) + rewards["memory"]
        pixel_play_day(entry)[2] += 1          # 🎮 and the games pay a bit more today
        fresh = "lines" not in entry                 # an old save counts from its kept code, this one included
        had = pixel_lines(entry) - (pixel.code_lines(code) if fresh else 0)
        entry["lines"] = had + pixel.code_lines(code)
        rewards["lines"] = entry["lines"]
        passed = [m for m in pixel.LINES_MILESTONES if had < m <= entry["lines"]]
        if passed:
            rewards["lines_milestone"] = passed[-1]
            pixel_feed_add(f"💻 {hang_name(p)} has written {passed[-1]} lines of code!")
            if passed[-1] >= 50:            # 📽️ a big one goes on the projector
                room_event("learned", what="lines", about=passed[-1], by=hang_name(p))
        if entry["lines"] >= pixel.LINES_BADGE:
            pixel_badge(p, "coder", earned)
        rewards["play_more"] = pixel.PLAY_PER_MISSION
        hang_fill(pixel.MISSION_POINTS)
        # 🥚 The last mission of a chapter: an egg to hatch, so coding leads to pets.
        whole = all((entry["solved"].get(lv["key"]) or [False])[0] for lv in pixel.LEVELS if lv["chapter"] == chapter)
        egg = pixel.CHAPTER_EGGS.get(pixel.CHAPTERS[chapter]["key"])
        if egg and whole and len(entry["eggs"]) < pixel.EGG_MAX and len(entry["pets"]) + len(entry["eggs"]) < pixel.PET_MAX:
            entry["eggs"].append({"egg": egg, "warm": 0})
            rewards["egg"], rewards["egg_name"], rewards["eggs"] = egg, pixel.EGGS[egg]["name"], entry["eggs"]
        left = [g for g in pixel.BOX_GIFTS if g not in entry["gifts"]]
        if left:
            rewards["gift"] = random.choice(left)
            entry["gifts"].append(rewards["gift"])
        if needed and not pixel_hang_needs(entry):
            rewards["hang_opened"] = True
        if key == pixel.FREE_AFTER:
            rewards["free_opened"] = True
    if key == "m1" and out["stars"][0]:
        pixel_badge(p, "move", earned)
        steps = pixel.compile_move(out["steps"])
        entry["move"] = {"steps": steps, "title": entry["move"]["title"] if entry["move"] else "My Move",
                         "loop": out["stars"][1], "big": out["stars"][2],
                         "actions": sum(1 for s in steps if s["do"] != "wait")}
        rewards["move"] = pixel_move_public(entry)
    if pixel_stars(entry) == 3 * len(pixel.LEVELS):
        pixel_badge(p, "all", earned)
    # Your turn counts only on a mission finished before, so a first finish is always the mission's own win.
    remixed = out["stars"][0] and old[0] and out.get("remix") and key not in entry["remixed"]
    if remixed:
        entry["remixed"].append(key)
        rewards["remixed"] = True
        day["turns"] += 1
        kid["turns"] += 1
        monster_hit(p, rewards)
        pixel_badge(p, "remix", earned)
        pixel_feed_add(f"🎨 {hang_name(p)} did Your turn on {pixel.LEVEL_BY_KEY[key]['name']}")
    lv = pixel.LEVEL_BY_KEY[key]
    # A Fix it counts only after the mission is finished, and only when the page says it's one.
    fixed = bool(fixing is True and old[0] and out.get("fix") and key not in entry["fixed"])
    if fixed:
        entry["fixed"].append(key)
        rewards["fixed"] = True
        day["fixes"] += 1
        kid["fixes"] += 1
        monster_hit(p, rewards)
        pixel_badge(p, "fix", earned)
        pixel_feed_add(f"🐞 {hang_name(p)} fixed the bug in {lv['name']}")
        if not rewards.get("bug") and fix_is_sneaky(key):      # 🪰 a bug with no red message, caught by watching
            bug_catch(p, "sneaky", rewards, earned, count=False)
    # 📘 The code book keeps the code of a first finish, a Your turn and a Fix it, with the day, for the teacher.
    for what, now in (("done", first), ("turn", remixed), ("fix", fixed)):
        if now:
            entry["book"].setdefault(key, {})[what] = {"at": int(time.time()), "code": code[:pixel.MAX_CODE],
                                                       **({"typed": eased} if what == "done" else {})}
    right = False
    if lv["guess"] and type(guess) is int and key not in entry["guessed"]:     # only the first guess counts
        entry["guessed"].append(key)
        right = guess == lv["guess"][2]
        pixel_grasp_note(entry, key, "guess", right)
        rewards["guess"] = {"right": right, "answer": lv["guess"][1][lv["guess"][2]]}
    if first or remixed or fixed:
        power_charge(p, "mission")
    mastered = not was_mastered and pixel_mastered(entry, key)
    if mastered:
        rewards["mastered"] = True
        day["mastered"] = day.get("mastered", 0) + 1
        kid["mastered"] = kid.get("mastered", 0) + 1
        pixel_feed_add(f"💎 {hang_name(p)} mastered {lv['name']}!")
        room_event("learned", what="master", about=lv["name"], by=hang_name(p))
        if sum(pixel_mastered(entry, k) for k in pixel.LEVEL_ORDER) >= pixel.MASTER_BADGE:
            pixel_badge(p, "master", earned)
    gained = pixel_stars(entry) - before
    day["stars"] += gained
    kid["stars"] += gained
    pay = (pixel.COINS_STAR * gained + (pixel.COINS_FIRST if first else 0)
           + (pixel.REMIX_COINS if remixed else 0) + (pixel.GUESS_COINS if right else 0)
           + (pixel.FIX_COINS if fixed else 0) + rewards.get("typed_coins", 0)
           + (pixel.MASTER_COINS if mastered else 0))
    if pay and random.random() < pixel.LUCKY_CHANCE:
        pay *= 2
        rewards["lucky"] = True
        pixel_feed_add(f"🍀 {hang_name(p)} got LUCKY: double coins!")
    if pay and pixel_rush_left():
        pay *= 2
        rewards["rush"] = True
    coins = pixel_pay(p, pay, play=False)
    if gained:
        day_job(p, "star")
    # 🧱 A brick for the class's Fun Park, and 🪄 what finishing or mastering a whole chapter wins.
    if first:                           # 🎟️ a golden ticket for a new mission beyond what's needed
        rewards["ticket"] = pixel_tickets.ticket_mission(entry, ticket_lesson(p), kid["missions"])
    if first and island_shell(p):
        rewards["shell"] = True         # 🐚 one more shell on the student's island beach
    bricks = bool(first) + bool(remixed) + bool(fixed)
    if bricks:
        rewards["bricks"], rewards["ride"] = bricks, park_brick(p, bricks)
        rewards["park"] = park_view(p)
        rewards["berries"] = pet_berries(entry)
    for ch, level in magic_won(entry).items():
        if had_magic.get(ch, 0) < level:
            spell = pixel_magic.SPELLS[ch]
            rewards["spell"] = {"key": ch, "super": level == 2}
            pixel_feed_add(f"🪄 {hang_name(p)} won {'SUPER ' if level == 2 else ''}{spell['name']} magic!")
            room_event("learned", what="magic", about=("SUPER " if level == 2 else "") + spell["name"], by=hang_name(p))
    belt = belt_view(entry)["have"]
    if belt > had_belt:                 # 🥋 a new belt: on the win card, the class feed and the name tag
        b = pixel.BELTS[belt - 1]
        rewards["belt"] = {"icon": b["icon"], "name": b["name"], "about": b["about"]}
        pixel_feed_add(f"🪐 {hang_name(p)} reached the {b['icon']} {b['name']}!")
        spot = pixel_room["here"].get(p["id"])
        if spot:
            spot["belt"] = b["icon"]
            room_event("belt", seat=spot["seat"], belt=b["icon"], name=b["name"])
    if out["stars"][0]:
        thanks = friend_helped(p, key)          # 🤝 a friend said they'd help with this one
        if thanks:
            rewards["helped_by"] = thanks
    fewer, lines = entry.setdefault("fewer", {}), pixel.code_lines(code)     # ⛳ {mission: "asked" or "done"}
    pip_lines = pixel.code_lines(pixel.LEVEL_BY_KEY[key]["reference"]) if key in pixel.LEVEL_BY_KEY else 0
    if out["stars"][0] and pip_lines and not out["error"]:
        if fewer.get(key) == "asked" and lines <= pip_lines:
            fewer[key] = "done"
            rewards["fewer"] = {"done": True, "lines": lines, "pip": pip_lines, "coins": pixel_pay(p, pixel.FEWER_COINS, play=False)}
            pixel_feed_add(f"⛳ {hang_name(p)} did {pixel.LEVEL_BY_KEY[key]['name']} in just {lines} lines!")
        elif extras_of(entry)["fewer"] and (fewer.get(key) == "asked" or (key not in fewer and lines > pip_lines and entry.get("speed") != "gentle"
                                                                         and entry["runs"][key] <= pixel.FEWER_TRIES)):
            fewer[key] = "asked"
            rewards["fewer"] = {"done": False, "lines": lines, "pip": pip_lines, "coins": pixel.FEWER_COINS}
    doors = entry.setdefault("doors", [])
    if out["stars"][0] and winter() and len(doors) < pixel.WINTER_DOORS and pixel_day_name() not in doors:
        doors.append(pixel_day_name())          # 📅 today's door on the winter calendar
        rewards["door"] = {"n": len(doors), "coins": pixel_pay(p, pixel.DOOR_COINS, play=False)}
        home_thing = pixel.DOOR_HOME.get(len(doors))
        if home_thing:                          # 🔮 a home thing, or its price in coins if they have one
            if pixel_has(entry, home_thing):
                rewards["door"]["coins"] += pixel_pay(p, pixel.DOOR_HOME_COINS, play=False)
            else:
                entry["stuff"].append(home_thing)
                rewards["door"]["home"] = {"key": home_thing, "name": pixel.FURNITURE[home_thing]["name"]}
        if len(doors) == pixel.WINTER_DOORS:     # 🎉 the last door: a little party for them, and the class hears
            rewards["door"]["last"] = True
            pixel_feed_add(f"🎉 {hang_name(p)} opened every door of the ❄️ winter calendar!")
            spot = pixel_room["here"].get(p["id"])
            if spot:
                room_event("fx", loc=spot["loc"], seat=spot["seat"], name="confetti", x=spot["x"])
    # 🔓 What this run won: 🏅 coding prizes and the ⭐ Level road, for the win card.
    won = [k for k in pixel_owned(entry) if k not in had_prizes and (pixel.GIFTS[k].get("goal") or pixel.GIFTS[k].get("level"))]
    for k in won:
        if pixel.GIFTS[k].get("goal") and pixel.GIFTS[k]["goal"][0] in pixel_items.CODE_GOALS:
            pixel_feed_add(f"🏅 {hang_name(p)} unlocked the {pixel.GIFTS[k]['name']} by coding!")
    won += pixel_prizes(p)
    if won:
        rewards["unlocked"], rewards["gifts"], rewards["stuff"] = won, pixel_owned(entry), entry["stuff"]
    shut_now = hang_shut(entry)
    opened = [pane for pane in shut_before if pane not in shut_now]
    if opened and not pixel_hang_needs(entry):
        rewards["tabs_opened"] = opened
        names = {"home": "🏠 Home", "pets": "🐾 Pets", "shop": "🛍️ Shop", "art": "🖼️ Art", "make": "✏️ Make", "party": "🎉 Party", "island": "🏝️ Island"}
        pixel_feed_add(f"🔓 {hang_name(p)} opened {' and '.join(names[k] for k in opened)} by coding!")
    if first or remixed or fixed or mastered or gained:
        rewards["progress"] = pixel_progress(entry)
    return dict(rewards, gained=gained, badges=earned, coins=coins)


# ---- The Hang out: everyone's pal on one screen, at the same moment -------------
# It's in memory only, and seats are what travel, because a player id works as a
# login. Words are tapped from a list unless the teacher turns typing on.
ROOM_EVENTS = 500
# Big class moments the projector must show even while Auto is looking into a
# home. A game start or a Pal ball goal says so with `moment` instead of a kind.
ROOM_MOMENTS = {"mymove", "shower", "party", "photo", "wedding", "birthday"}
ROOM_AWAY = 14             # seconds without a word from a browser before a pal leaves
SHOWER_FIRST = 75          # seconds after the first pal arrives
SHOWER_GAP = (150, 210)    # seconds between star showers
SHOWER_SECONDS = 14
COMBO_SECONDS = 4          # catches this close together count as a combo
CLAP_GAP = .25             # seconds between one student's claps
LEVELUP_CLAP = 8           # seconds friends can 👏 clap for a pal that just levelled up
PERFORM_GAP = 30           # seconds between one student's Free stage shows in the Hang out
FIVE_GAP = 1.2             # seconds between one student's high-fives
FIVES_FOR_BADGE = 5
COMBO_FOR_BADGE = 5
# 🎉 An open house: a child invites the whole Hang out into their home for a couple
# of minutes. One per child, two in the class at once, then a cool-down.
OPENHOUSE_SECONDS = 120
OPENHOUSE_INVITE_SECONDS = 20
OPENHOUSE_MAX = 2
OPENHOUSE_COOLDOWN = 300
OPENHOUSE_CONFETTI_GAP = 6
room_news = threading.Condition()


def room_empty():
    return {"seq": 0, "seats": 0, "here": {}, "events": [], "shower": None, "next_shower": 0,
            "shower_after_birthday": False, "game": None, "game_serial": 0,
            "wedding": None, "wedding_serial": 0, "photo": None, "photo_last": 0, "birthday": None, "birthday_serial": 0, "openhouses": [], "tinkers": {}, "cave": {"lit": [None] * pixel_bolt.CAVE_STONES, "open": False, "opened": 0}}


pixel_room = dict(room_empty(), open=True, words=False)
pixel_bigshow = {"n": 0, "show": None}     # 🎬 the last show the teacher put on the projector
pixel_recap = {"n": 0, "recap": None}      # 📋 the last end-of-lesson recap the teacher put on it
pixel_lesson = {"n": 0, "lesson": None}    # 🧩 the last Same problem the teacher put on it, with no names

# ---- 🖼️ The class mural: one picture the whole class paints together -------------
# It lives in the class state, so it survives a restart. Each square keeps the
# player id that painted it. The grid and who are strings of 40 * 24 characters:
# the grid is a colour number (0-f) or ".", and who is a slot in `names` or ".".
# That keeps a full mural about 2 KB in the save file.
MURAL_W, MURAL_H = 40, 24
MURAL_CELLS = MURAL_W * MURAL_H
MURAL_COLOURS = ("#e8294f", "#ff8f3f", "#ffd23f", "#8ee06b", "#2fbf71", "#35d0bd",
                 "#3ec5ff", "#2f6fe4", "#a05ce8", "#ff5fa2", "#ffffff", "#3b2a20",
                 "#f3c98b", "#c0c7d6", "#7a4318", "#b7f0ff")
MURAL_IDEAS = ("A rainbow!", "Our class pets", "Under the sea", "A giant pal",
               "A garden", "Space adventure", "A sunny day", "Our dream school",
               "A big party", "Funny faces")
MURAL_WHO_CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
MURAL_REWARD_AT = 10        # paints today for the little daily treat
MURAL_BATCH_SECONDS = .4    # squares from everyone are sent together, not one event each
MURAL_PAINT_GAP = 1.0       # at most 3 squares a second for one student
MURAL_PAINT_MAX = 3
mural_out = []              # squares waiting for the next batch event
mural_batch_timer = [None]


def mural_idea(day=None):
    """Today's small drawing idea, the same on every screen."""
    day = day or pixel_day_name()
    return MURAL_IDEAS[sum(map(ord, day)) % len(MURAL_IDEAS)]


def mural_state():
    """The class mural, made or repaired if this save came from before murals."""
    m = pixel_class.get("mural")
    if not isinstance(m, dict):
        m = pixel_class["mural"] = {}
    names = m.get("names")
    names = [str(pid) for pid in names if isinstance(pid, str)][:len(MURAL_WHO_CHARS)] if isinstance(names, list) else []
    grid, who = m.get("grid"), m.get("who")
    if not isinstance(grid, str) or len(grid) != MURAL_CELLS or any(ch not in ".0123456789abcdef" for ch in grid):
        grid = "." * MURAL_CELLS
    if not isinstance(who, str) or len(who) != MURAL_CELLS:
        who = "." * MURAL_CELLS
    else:
        who = "".join(ch if ch == "." or (ch in MURAL_WHO_CHARS and MURAL_WHO_CHARS.index(ch) < len(names)) else "." for ch in who)
    day = pixel_day_name()
    m.update(grid=grid, who=who, names=names)
    if m.get("day") != day:
        m["day"], m["idea"] = day, mural_idea(day)
    return m


def mural_slot(m, pid):
    """The who character slot for a player, adding them to the small names list."""
    if pid in m["names"]:
        return m["names"].index(pid)
    if len(m["names"]) >= len(MURAL_WHO_CHARS):
        return None
    m["names"].append(pid)
    return len(m["names"]) - 1


def mural_counts(m):
    counts = [0] * len(m["names"])
    for ch in m["who"]:
        if ch != ".":
            at = MURAL_WHO_CHARS.index(ch)
            if at < len(counts):
                counts[at] += 1
    return counts


def mural_view(p=None):
    """The mural for a student screen or the projector. Names are masked by
    🏷️ Hide names; the teacher gets real names from mural_teacher_view."""
    m = mural_state()
    names = [hang_name(players[pid]) if pid in players else "A pal" for pid in m["names"]]
    counts = mural_counts(m)
    painted_today, reward_done, mine, me = 0, False, 0, None
    if p:
        entry = pixel_entry(p)
        day = entry.get("mural_day")
        if isinstance(day, list) and len(day) >= 3 and day[0] == pixel_day_name():
            painted_today, reward_done = int(day[1]), bool(day[2])
        if p["id"] in m["names"]:
            me = m["names"].index(p["id"])
            mine = counts[me]
    return {"w": MURAL_W, "h": MURAL_H, "grid": m["grid"], "who": m["who"],
            "names": names, "colours": list(MURAL_COLOURS), "idea": m["idea"],
            "painters": [{"name": names[i], "count": counts[i]} for i in range(len(names)) if counts[i]],
            "total": sum(counts), "mine": mine, "me": me, "painted_today": painted_today,
            "reward_at": MURAL_REWARD_AT, "reward_done": reward_done}


def mural_teacher_view():
    """The teacher's mural: real names, and who to remove."""
    m = mural_state()
    names = [players[pid]["name"] if pid in players else "A pal who left" for pid in m["names"]]
    counts = mural_counts(m)
    return {"w": MURAL_W, "h": MURAL_H, "grid": m["grid"], "who": m["who"], "names": names,
            "colours": list(MURAL_COLOURS), "idea": m["idea"], "total": sum(counts),
            "painters": [{"id": m["names"][i], "name": names[i], "count": counts[i]}
                         for i in range(len(names)) if counts[i]]}


def mural_schedule():
    """Send the squares gathered in the last moment as one room event."""
    if mural_batch_timer[0]:
        return
    timer = threading.Timer(MURAL_BATCH_SECONDS, mural_flush)
    timer.daemon = True
    mural_batch_timer[0] = timer
    timer.start()


def mural_queue(cells):
    if cells:
        mural_out.extend(cells)
        mural_schedule()


def mural_flush():
    """Called by the batch timer (and by tests). One event carries every square."""
    with lock:
        timer = mural_batch_timer[0]
        mural_batch_timer[0] = None
        if timer:
            timer.cancel()
        cells = list(mural_out)
        del mural_out[:]
        if cells:
            room_event("mural", loc=None, cells=cells)


def mural_emit_full():
    """A clear or remove changes many squares: send the whole picture once.
    Called while holding the room lock."""
    timer = mural_batch_timer[0]
    mural_batch_timer[0] = None
    if timer:
        timer.cancel()
    del mural_out[:]
    room_event("mural", loc=None, mural=mural_view(None))


def room_mural(p, spot, data):
    """One click on the wall. Paints, erases, or takes back your own last square."""
    m = mural_state()
    action = data.get("action")
    entry = pixel_entry(p)
    if action == "undo":
        slot = mural_slot(m, p["id"])
        at = m["who"].rfind(MURAL_WHO_CHARS[slot]) if slot is not None else -1
        if at < 0:
            return {"error": "nothing"}
        m["grid"] = m["grid"][:at] + "." + m["grid"][at + 1:]
        m["who"] = m["who"][:at] + "." + m["who"][at + 1:]
        mural_queue([[at, ".", ""]])
        pixel_save_soon()
        counts = mural_counts(m)
        return {"ok": True, "cell": at, "ink": ".", "mine": counts[slot], "me": slot,
                "painted_today": mural_view(p)["painted_today"]}
    if action != "paint":
        return {"error": "bad"}
    cell, ink = data.get("cell"), data.get("ink")
    if type(cell) is not int or not 0 <= cell < MURAL_CELLS or type(ink) is not int or not -1 <= ink < len(MURAL_COLOURS):
        return {"error": "bad"}
    now = time.time()
    times = [t for t in spot.get("mural_times", []) if now - t < MURAL_PAINT_GAP]
    if len(times) >= MURAL_PAINT_MAX and not no_wait(p):
        return {"error": "wait"}
    times.append(now)
    spot["mural_times"] = times
    ch = "." if ink < 0 else format(ink, "x")
    m["grid"] = m["grid"][:cell] + ch + m["grid"][cell + 1:]
    by = ""
    if ink < 0:
        m["who"] = m["who"][:cell] + "." + m["who"][cell + 1:]
    else:
        slot = mural_slot(m, p["id"])
        by = hang_name(p)
        m["who"] = m["who"][:cell] + (MURAL_WHO_CHARS[slot] if slot is not None else ".") + m["who"][cell + 1:]
    mural_queue([[cell, ch, by]])
    day = entry.get("mural_day")
    if not isinstance(day, list) or len(day) < 3 or day[0] != pixel_day_name():
        day = entry["mural_day"] = [pixel_day_name(), 0, False]
    coins, earned = 0, []
    if ink >= 0:                 # erasing is not "painting a square" for the treat
        day[1] = int(day[1]) + 1
        day_job(p, "mural")
        if day[1] >= MURAL_REWARD_AT and not day[2]:
            day[2] = True
            coins = pixel_pay(p, pixel.COINS_MURAL)
            pixel_badge(p, "mural", earned)
            pixel_feed_add(f"🖼️ {hang_name(p)} is painting the class mural!")
    pixel_save_soon()
    counts = mural_counts(m)
    slot = m["names"].index(p["id"]) if p["id"] in m["names"] else None
    return {"ok": True, "cell": cell, "ink": ch, "by": by, "coins": coins, "badges": earned,
            "mine": counts[slot] if slot is not None else 0, "me": slot,
            "painted_today": day[1], "reward_done": bool(day[2])}


def mural_clear():
    m = mural_state()
    m["grid"], m["who"] = "." * MURAL_CELLS, "." * MURAL_CELLS
    mural_emit_full()


def mural_remove(pid):
    """Take away one student's squares and nobody else's. Returns how many went."""
    m = mural_state()
    if pid not in m["names"]:
        mural_emit_full()
        return 0
    ch = MURAL_WHO_CHARS[m["names"].index(pid)]
    grid, who, removed = list(m["grid"]), list(m["who"]), 0
    for i, owner in enumerate(who):
        if owner == ch:
            grid[i], who[i], removed = ".", ".", removed + 1
    m["grid"], m["who"] = "".join(grid), "".join(who)
    mural_emit_full()
    return removed


def room_compact(pal):
    return {"size": pal["size"], "palette": pal["palette"], "frames": pal["frames"][:1], "marks": pal.get("marks", "")}


def room_buddies(entry):
    """A student's newest other drawings, which hang around with their pal. Off unless the child turns it on."""
    if not entry.get("buddies_on"):
        return []
    main = pixel_pal(entry)["key"]
    drawn = [d for d in entry["drawings"] if d["key"] != main and set(d["frames"][0]) != {"."}]
    return [room_compact(d) for d in drawn[:pixel.ROOM_BUDDIES]]


def pal_name(p):
    """🏷️ A child's display name in Pixel Pals, or their login name if they haven't picked one."""
    return pixel_entry(p).get("nick") or p["name"]


def hang_name(p):
    """The name other children see in the Hang out: a child can hide theirs."""
    return "Secret pal" if pixel_entry(p).get("hide_name") else pal_name(p)


def nick_problem(p, nick):
    """Why a typed display name can't be used, or "" if it's fine. Nobody can take a classmate's name."""
    if not pixel.made_name_ok(nick) or nick.lower() == "secret pal":
        return "Pick a different name."
    for q in players.values():
        if q is not p and nick.lower() in (q["name"].lower(), (q.get("pixel") or {}).get("nick", "").lower()):
            return "Someone in the class already has that name. Try another one."
    return ""


def room_row(spot):
    return ({k: spot[k] for k in ("seat", "name", "x", "y", "mood", "rest", "pal", "buddies", "wear", "prop")}
            | {"hid": bool(spot.get("hid")), "wear_art": spot.get("wear_art", {}), "crown": bool(spot.get("crown")),
               "hold": spot.get("hold"), "pet": spot.get("pet"), "lv": spot.get("lv", 1), "sleepy": bool(spot.get("sleepy")), "bolt": spot.get("bolt"), "title": "" if spot.get("hid") else spot.get("title", ""),
               "card": spot.get("card"), "belt": spot.get("belt", ""), "pose": spot.get("pose")})


def wear_art(entry):
    """The pictures of the drawings a student is wearing, by slot, so every screen can draw them."""
    mine = {w["key"]: w["art"] for w in entry["mywear"]}
    return {slot: mine[key] for slot, key in entry["wear"].items() if key in mine}


EVERYWHERE = object()


def room_event(kind, loc=EVERYWHERE, **more):
    """`loc` is where it happened: 0 is the world outside, and any other number is
    somebody's home. Left out, it's where the pal in `seat` is, or everywhere.
    `moment` marks a class-wide game moment (a start or a goal) for the projector."""
    room = pixel_room
    if loc is EVERYWHERE:
        spot = next((s for s in room["here"].values() if s["seat"] == more.get("seat")), None)
        loc = spot["loc"] if spot else None
    room["seq"] += 1
    room["events"].append(dict(more, n=room["seq"], kind=kind, loc=loc))
    del room["events"][:-ROOM_EVENTS]
    with room_news:
        room_news.notify_all()


def room_moment(event):
    """Whether the class projector should see this even while watching a home."""
    return event["kind"] in ROOM_MOMENTS or bool(event.get("moment"))


# 📸 Moments worth keeping: besides the class photo, the projector offers a picture when a
# wedding says "are married!" and when a fashion show reaches its results. The event carries
# the caption drawn into the PNG, so the projector does not have to guess names or the date.
PHOTO_SHOW_SECONDS = 120
PHOTO_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def photo_day():
    """Today, the way it goes in a photo caption: 18 Nov 2026."""
    now = time.localtime(time.time())
    shown = time.strftime("%d %b %Y", now)
    if re.fullmatch(r"\d{1,2} [A-Za-z]{3,} \d{4}", shown):
        day, month, year = shown.split()
        return f"{int(day)} {month} {year}"
    # Tests (and some systems) hand back an ISO date for every format. Read that when we can.
    iso = time.strftime("%Y-%m-%d", now)
    try:
        stamp = time.strptime(iso, "%Y-%m-%d")
    except (TypeError, ValueError):
        return shown
    return f"{stamp.tm_mday} {PHOTO_MONTHS[stamp.tm_mon - 1]} {stamp.tm_year}"


def photo_offer(style, caption, **more):
    """Ask the projector to keep this moment: a save button for two minutes."""
    room_event("photo", loc=0, style=style, caption=caption, seconds=PHOTO_SHOW_SECONDS, **more)


def hang_meter():
    return pixel_class.setdefault("hang", {"points": 0, "level": 0})


def hang_earned():
    """The rewards the class has filled the meter for so far."""
    return pixel.HANG_REWARDS[:hang_meter()["level"]]


def hang_places():
    return (list(pixel.HANG_PLACES) + [r["key"] for r in hang_earned() if r["kind"] == "place"]
            + list(pixel.ROLE_PLACES) + [pixel.COURT, pixel.MARKET, pixel.STREET, pixel.ART_PARK] + ([pixel.MUSEUM] if museum_open() else []) + [pixel_magic.PARK]
            + ([pixel.VILLAGE, pixel.WORKSHOP] if winter() else [])
            + ([pixel_bolt.CAVE] if pixel_room.get("cave", {}).get("open") else []))


def museum_open():
    """🏛️ Whether the class has opened the Museum: at the party after the last of HANG_REWARDS."""
    return bool(hang_meter().get("museum"))


def winter():
    """❄️ Whether the Snow Village is open today."""
    now = time.localtime(time.time())
    return pixel.winter_on(now.tm_mon, now.tm_mday)


def hang_width():
    return pixel.PLACE_W * len(hang_places())


def hang_view():
    meter = hang_meter()
    coming = (pixel.HANG_REWARDS[meter["level"]] if meter["level"] < len(pixel.HANG_REWARDS)
              else pixel.MUSEUM_REWARD if not meter.get("museum") else party_egg_reward(meter.get("eggs", 0) + 1))
    return {"points": meter["points"], "goal": pixel.party_goal(meter["level"]), "next": coming["name"] if coming else None}


def party_egg_reward(n):
    egg = pixel.party_egg(n)
    return {"kind": "egg", "key": egg, "name": f"🥚 A {pixel.EGGS[egg]['name'].lower()} for everyone"}


def party_eggs_sync(entry):
    """🥚 Hands a student the class's party eggs they haven't had yet. True if there were any."""
    have, got = hang_meter().get("eggs", 0), entry.get("party_eggs", 0)
    if got >= have:
        return False
    new = list(range(got + 1, have + 1))[-pixel.PARTY_EGGS_AT_ONCE:]
    for n in new:
        if len(entry["eggs"]) < pixel.EGG_MAX and len(entry["pets"]) + len(entry["eggs"]) < pixel.PET_MAX:
            entry["eggs"].append({"egg": pixel.party_egg(n), "warm": 0})
    entry["party_eggs"] = have
    pixel_save_soon()
    return True


def hang_fill(points):
    """More in the class's party meter. A full meter is a party for everyone."""
    meter = hang_meter()
    meter["points"] += points
    while meter["points"] >= pixel.party_goal(meter["level"]):
        meter["points"] -= pixel.party_goal(meter["level"])
        reward = pixel.HANG_REWARDS[meter["level"]] if meter["level"] < len(pixel.HANG_REWARDS) else None
        if not reward and not meter.get("museum"):      # 🏛️ the Museum comes after the last of them
            meter["museum"] = True
            reward = pixel.MUSEUM_REWARD
            room_event("museum", loc=0, wall=museum_wall())
        elif not reward:        # every reward is in: an egg for everyone
            meter["eggs"] = meter.get("eggs", 0) + 1
            reward = party_egg_reward(meter["eggs"])
        meter["level"] += 1
        pixel_feed_add(f"🎉 Class party!{' New: ' + reward['name'] if reward else ''}")
        if reward:
            unlocks = pixel_day()["unlocks"]
            if reward["name"] not in unlocks:
                unlocks.append(reward["name"])
        room_event("party", reward=reward, meter=hang_view())
    pixel_save_soon()


def room_star_x():
    """Stars fall near somebody, wherever in the world they've got to."""
    near = random.choice([s["x"] for s in pixel_room["here"].values() if not s["loc"]] or [160])
    return max(20, min(hang_width() - 20, near + random.randint(-140, 140)))


def room_start_shower():
    room, now = pixel_room, time.time()
    room["shower"] = {"ends": now + SHOWER_SECONDS,
                      "stars": [{"id": i, "x": room_star_x(), "delay": random.randint(0, 3500)}
                                for i in range(min(24, 8 + len(room["here"])))]}
    room_event("shower", loc=0, stars=room["shower"]["stars"], seconds=SHOWER_SECONDS)


# Kid-started rounds. Positions and catches are decided here, never by a browser.
GAME_JOIN_SECONDS = 15
GAME_HIDE_SECONDS = 20
GAME_ROUND_SECONDS = 90
GAME_SPEED = 85
GAME_WIDTH = 640                 # Park + Wedding garden, available to every class
GAME_KINDS = ("hide", "tag", "race", "dance", "code", "draw", "apples", "ball", "fashion", "petrace", "prop")
GAME_TITLES = {"hide": "Hide & seek", "tag": "Tag", "race": "Red light, green light", "dance": "Copy the dance", "code": "a Code race",
               "draw": "Draw & guess", "apples": "Apple grab", "ball": "Pal ball", "fashion": "Fashion show", "petrace": "a Pet race", "prop": "Prop Hunt"}
GAME_RECAP_ICONS = {"hide": "🙈", "tag": "🏃", "race": "🚦", "dance": "💃", "code": "💻",
                    "draw": "🎨", "apples": "🍎", "ball": "⚽", "fashion": "👗", "petrace": "🐾", "prop": "🫥"}
GAME_RECAP_NAMES = {"hide": "Hide & seek", "tag": "Tag", "race": "Red light, green light",
                    "dance": "Copy the dance", "code": "Code race", "draw": "Draw & guess",
                    "apples": "Apple grab", "ball": "Pal ball", "fashion": "Fashion show", "petrace": "Pet race", "prop": "Prop Hunt"}
# 🐾 Pet race: the pets run from the start line to the flag on their own, a little faster or slower
# each moment, and a 📣 cheer from the owner gives a small push. Cheers are capped, so tapping
# faster than PETRACE_CHEER_GAP does nothing more. Pals stand behind the start line and watch.
PETRACE_SECONDS = 45
PETRACE_PACE = (.032, .05)       # the share of the track a pet runs each second
PETRACE_CHEER = .012             # one cheer's push: at most about a third faster, so luck still counts
PETRACE_CHEER_GAP = .6           # seconds between cheers that count
STILL_GAMES = ("code", "draw")   # everyone stands in a row in the Park, and nothing is hidden
APPLE_SECONDS = 60               # one short round, so the next game can start
APPLE_COUNT = 5                  # apples on the ground at once
APPLE_REACH = 16                 # how close a pal has to walk to grab one
APPLE_GAP = 34                   # apples keep this far apart, so two are never picked up together
APPLE_GOLD_CHANCE = .12          # an occasional golden apple
APPLE_WORTH, APPLE_GOLD_WORTH = 1, 3
BALL_SECONDS = 90                # one round, like the other team games
BALL_REACH = 15                  # how close a pal has to walk to kick the ball
BALL_KICK = 270                  # starting speed of a kick, in game pixels per second
BALL_FRICTION = 2.4              # per second: the ball slows to a stop on the grass
BALL_STOP = 8                    # slower than this and it stops
BALL_BOUNCE = .72                # how much speed is kept bouncing off a line
BALL_TOP, BALL_BOTTOM = .04, .96     # the top and bottom of the ground band
BALL_WALL = 8                    # where the ball bounces off the end of the world
BALL_GOAL_AT = 14                # how far into a goal the ball gets before it counts
BALL_GOAL_TOP, BALL_GOAL_BOTTOM = .28, .92      # the mouth of each goal
BALL_GOAL_PAUSE = 2              # seconds the ball rests in the goal before the middle again
BALL_KICK_GAP = .25              # seconds between kicks, so a pal can't push it in one long shove
FASHION_DRESS_SECONDS = 40       # time to put on a look before the runway starts
FASHION_REACTIONS = ("👏", "😍", "✨")
FASHION_REACT_GAP = .4           # seconds between one student's reactions, so a tap-fest can't flood the class
FASHION_THEMES = (
    {"key": "pink", "icon": "🌸", "words": "Something pink"},
    {"key": "beach", "icon": "🏖️", "words": "Ready for the beach"},
    {"key": "royal", "icon": "👑", "words": "Royal"},
    {"key": "spooky", "icon": "🎃", "words": "Spooky"},
    {"key": "snow", "icon": "❄️", "words": "Snow day"},
    {"key": "party", "icon": "🎉", "words": "Party time"},
    {"key": "sporty", "icon": "⚽", "words": "Sporty"},
    {"key": "drawing", "icon": "🎨", "words": "Your own drawing!"},
    {"key": "stars", "icon": "⭐", "words": "Starry sky"},
    {"key": "rainbow", "icon": "🌈", "words": "Rainbow colours"},
)
FASHION_AWARDS = {
    "own": ("🎨", "Made it myself"),
    "clap": ("👏", "Most claps"),
    "sparkly": ("😍", "Most sparkly"),
    "brave": ("🌟", "Brave first walk"),
    "colours": ("🌈", "Best colours"),
    "twirl": ("✨", "Best twirl"),
}
RACE_START, RACE_END = 30, 600
RACE_SECONDS = 90
RACE_STEP = 34                   # how far one click or key press runs, so stopping is just not pressing
RACE_GREEN, RACE_RED = (2.5, 4.5), (1.8, 3)      # seconds each light lasts
RACE_GRACE = .8                  # seconds to stop after the light turns red
RACE_BACK = 70                   # how far back a pal goes for moving on red
DANCE_ROUNDS = 3
DANCE_READY = 3                  # seconds to look at the dance before it starts
DANCE_FREEZE = 1                 # seconds a wrong move costs
CODE_SECONDS = (75, 100, 120)    # seconds for each Code race round, longer as the jobs grow
CODE_PAUSE = 8                   # seconds between rounds, showing the fastest code
CODE_RUN_GAP = .8                # seconds between one student's runs
CODE_MAX = 1000                  # characters of code in one run
CODE_SOLVE_COINS = 3             # for each job solved, paid as coding coins
CODE_BONUS_COINS = 1             # for the bonus after solving: the whole job 2 times
CODE_ANSWER_AFTER = 30           # seconds into a round before 💡 Help shows a whole answer
DRAW_SECONDS = 60                # for each picture
DRAW_TURNS = 5                   # pictures in one game at most, so a big class's game doesn't go on and on
DRAW_PAUSE = 5                   # seconds showing what it was, before the next picture
DRAW_WRONG_WAIT = 3              # seconds before guessing again after a wrong guess
DRAW_POINTS = (3, 2)             # the first right guess, the second, and 1 for everyone after
# Hiding places belong to the place they stand in: park things in the Park (x under 320),
# wedding things in the Wedding garden. "at" finishes the sentence "You're hidden ...".
GAME_COVER = [
    {"key": "oak", "name": "Old oak", "kind": "oak", "x": 66, "y": .34, "at": "behind the old oak"},
    {"key": "log", "name": "Hollow log", "kind": "log", "x": 128, "y": .82, "at": "inside the hollow log"},
    {"key": "picnic", "name": "Picnic table", "kind": "picnic", "x": 196, "y": .78, "at": "under the picnic table"},
    {"key": "berries", "name": "Berry bush", "kind": "bush", "x": 280, "y": .85, "at": "behind the berry bush"},
    {"key": "roses", "name": "Rose hedge", "kind": "bush", "x": 376, "y": .83, "at": "behind the rose hedge"},
    {"key": "gifts", "name": "Wedding gifts", "kind": "gifts", "x": 424, "y": .79, "at": "behind the wedding gifts"},
    {"key": "crates", "name": "Flower crates", "kind": "crate", "x": 536, "y": .79, "at": "behind the flower crates"},
    {"key": "marquee", "name": "Party tent", "kind": "tent", "x": 590, "y": .86, "at": "inside the party tent"},
]


def game_seats():
    return {s["seat"]: (pid, s) for pid, s in pixel_room["here"].items()}


def game_teams(joined):
    """Split players in join order: first Blue, next Orange, and so on. Odd numbers are fine."""
    return {seat: ("blue" if i % 2 == 0 else "orange") for i, seat in enumerate(joined)}


def ball_spot(team, n):
    """A kick-off spot on the team's own half, in rows, so a big class isn't one heap."""
    col, row = n % 4, n // 4
    x = 268 - col * 56 if team == "blue" else 372 + col * 56
    return max(24, min(GAME_WIDTH - 24, x)), round(min(.9, .3 + row * .2), 2)


def game_distance(a, b):
    return ((a["x"] - b["x"]) ** 2 + ((a["y"] - b["y"]) * pixel.GROUND_DEEP) ** 2) ** .5


def game_apple(game):
    """A new apple on a free patch of ground, away from the other apples and the pals.
    The server picks every spot, so every screen sees the same apples."""
    for _ in range(40):
        x, y = random.uniform(20, GAME_WIDTH - 20), random.uniform(.05, .95)
        spot = {"x": x, "y": y}
        if any(game_distance(spot, a) < APPLE_GAP for a in game["apples"]):
            continue
        if any(game_distance(spot, c) < APPLE_GAP for c in GAME_COVER):     # keep apples out of the hiding places
            continue
        if any(game_distance(spot, m) < APPLE_REACH + 12 for m in game["motion"].values()):
            continue
        break
    game["apple_serial"] = game.get("apple_serial", 0) + 1
    return {"id": game["apple_serial"], "x": round(x, 1), "y": round(y, 2),
            "gold": random.random() < APPLE_GOLD_CHANCE}


def game_finish(message, reward=False, winners=()):
    game = pixel_room["game"]
    if not game or game["phase"] == "results":
        return
    game.update(phase="results", until=time.time() + 10, message=message)
    game["rewards"] = {}
    if reward:
        first_pid = None
        for seat in game["joined"]:
            pair = game_seats().get(seat)
            if not pair:
                continue
            p = players.get(pair[0])
            if not p:
                continue
            first_pid = first_pid or p["id"]
            pixel_day_kid(p)["games"] += 1
            entry, earned = pixel_entry(p), []
            rounds = entry.setdefault("play_rounds", {})
            rounds[game["kind"]] = rounds.get(game["kind"], 0) + 1
            pixel_badge(p, "play_" + game["kind"], earned)
            # First completed round of each game, then every third round: a gift.
            gift = None
            if rounds[game["kind"]] == 1 or rounds[game["kind"]] % 3 == 0:
                left = [g for g in pixel.BOX_GIFTS if g not in pixel_owned(entry)]
                if left:
                    gift = random.choice(left)
                    entry["gifts"].append(gift)
            coins = pixel_pay(p, pixel.COINS_ROUND + (pixel.COINS_WIN if seat in winners else 0))
            day_job(p, "game")
            game["rewards"][seat] = {"badges": earned, "gift": gift, "points": 2, "coins": coins, "won": seat in winners}
        day = pixel_day()
        day["games"][game["kind"]] = day["games"].get(game["kind"], 0) + 1
        if first_pid and day["first_game"] is None:
            day["first_game"] = {"pid": first_pid, "kind": game["kind"]}
        hang_fill(2 * len(game["rewards"]))
        pixel_save_soon()
    room_event("game", message=message)


def fashion_walk_seconds(count):
    """One walk each: a small group gets a longer twirl, a big class gets 3 seconds
    so the whole round still fits under about two minutes with the 40-second dress-up."""
    return 6 if count <= 8 else 4 if count <= 14 else 3


def fashion_next(game, now):
    """Puts the next walker at the front of the runway, skipping anyone who has left."""
    seats = game_seats()
    while game["walk_queue"]:
        seat = game["walk_queue"].pop(0)
        if seat not in game["joined"] or seat not in seats:
            continue
        game["walker"] = seat
        game["walk_no"] += 1
        game["walk_started"] = now
        game["walk_until"] = now + game["walk_len"]
        game["pose_stage"] = 0
        game["pose_at"] = now + min(1.3, max(.5, game["walk_len"] * .25))
        game.setdefault("reactions", {}).setdefault(seat, {e: 0 for e in FASHION_REACTIONS})
        spot = seats[seat][1]
        spot.update(rest=None)
        # Up to the back of the runway in a twinkle, then a walk down to the front.
        spot.update(x=FASHION_X, y=FASHION_BACK)
        game["motion"][seat] = {"x": FASHION_X, "y": FASHION_BACK, "tx": FASHION_X, "ty": FASHION_FRONT, "at": now}
        room_event("fx", loc=spot.get("loc", 0), seat=seat, name="stars", x=FASHION_X)
        game["until"] = now + game["walk_len"] * (1 + len(game["walk_queue"]))
        room_event("game", message=f"✨ {spot['name']} on the runway! Theme: {game['theme']['words']}",
                   moment="game", focus=seat)
        return True
    game["walker"] = None
    game["walk_until"] = 0
    return False


FASHION_X, FASHION_BACK, FASHION_FRONT = 160, .3, .86     # the runway down the middle of the Park


def fashion_side(i):
    """Audience seat i: left and right of the runway in turn, three across and five deep."""
    k, right = i // 2, i % 2
    col, row = k % 3, k // 3 % 5
    x = 295 - col * 38 if right else 25 + col * 38
    return {"x": x, "y": round(.32 + row * .14, 2)}


def fashion_runway(game, now):
    """Dress-up is over: every joined player gets one short walk and a turn in the spotlight."""
    game.update(phase="runway", ready=[], walk_queue=list(game["joined"]), walker=None, walk_no=0,
                walk_len=fashion_walk_seconds(len(game["joined"])), walk_until=0, walk_started=0,
                reactions={s: {e: 0 for e in FASHION_REACTIONS} for s in game["joined"]},
                awards={}, walked=[], pose_stage=0, pose_at=0)
    game["until"] = now + game["walk_len"] * len(game["joined"])
    room_event("game", message=f"🎉 The runway is ready! Theme: {game['theme']['icon']} {game['theme']['words']}",
               moment="game", focus=game["host"])
    fashion_next(game, now)


def fashion_awards(game, seats, now):
    """A kind ribbon for every walker. Nobody wins, nobody loses, and ties are fine."""
    reactions = game.get("reactions", {})
    joined = [s for s in game["joined"] if s in seats]
    top_clap = max((reactions.get(s, {}).get("👏", 0) for s in joined), default=0)
    top_spark = max((reactions.get(s, {}).get("✨", 0) for s in joined), default=0)
    first = next((s for s in game.get("walked", []) if s in joined), None)
    awards = {}
    for seat in joined:
        wear = seats[seat][1].get("wear", {})
        mine = any(isinstance(key, str) and key.startswith("my:") for key in wear.values())
        got = reactions.get(seat, {})
        if mine:
            key = "own"
        elif top_clap and got.get("👏", 0) == top_clap:
            key = "clap"
        elif top_spark and got.get("✨", 0) == top_spark:
            key = "sparkly"
        elif seat == first:
            key = "brave"
        elif sum(1 for key in wear.values() if key) >= 2:
            key = "colours"
        else:
            key = "twirl"
        icon, name = FASHION_AWARDS[key]
        awards[seat] = {"key": key, "icon": icon, "name": name}
    game["awards"] = awards
    was = game["phase"]
    game_finish(f"🌈 What a show! Theme: {game['theme']['words']}. Every walker got a kind ribbon!",
                reward=True)
    if was != "results":            # once, at the moment the ribbons show: the projector can keep it
        photo_offer("fashion", f"👗 Fashion show · Theme: {game['theme']['words']} · {photo_day()}",
                    x=FASHION_X, theme=game["theme"])


def fashion_tick(game, seats, now):
    """Dress-up, then one walk at a time, with reactions and a kind ribbon at the end."""
    if game["phase"] == "dressing":
        game["ready"] = [s for s in game.get("ready", []) if s in game["joined"]]
        if now >= game["until"] or (game["joined"] and all(s in game["ready"] for s in game["joined"])):
            fashion_runway(game, now)
        return
    if game["phase"] != "runway":
        return
    walker = game.get("walker")
    if walker is not None and (walker not in game["joined"] or walker not in seats):
        game["walker"] = None                  # they closed the tab or left: the show goes on
        game["pose_stage"] = 0
        if not fashion_next(game, now):
            fashion_awards(game, seats, now)
        return
    if walker is None:
        if not fashion_next(game, now):
            fashion_awards(game, seats, now)
        return
    if game.get("pose_stage") == 0 and now >= game.get("pose_at", now):
        room_event("move", seat=walker, name="spin")
        game["pose_stage"] = 1
        game["pose_at"] = now + max(.7, game["walk_len"] * .45)
    elif game.get("pose_stage") == 1 and now >= game.get("pose_at", now):
        room_event("move", seat=walker, name="cheer")
        game["pose_stage"] = 2
    if now < game["walk_until"]:
        return
    pair = seats.get(walker)
    if pair:                                   # a walk that finished counts for today's fashion job
        day_job(players.get(pair[0]), "fashion")
    game.setdefault("walked", []).append(walker)
    motion = game["motion"].get(walker)
    if motion:                                 # back to their seat at the side, so the next walker has the runway
        home = fashion_side(game["joined"].index(walker) if walker in game["joined"] else 0)
        motion.update(tx=home["x"], ty=home["y"], at=now)
    game["walker"] = None
    game["pose_stage"] = 0
    if not fashion_next(game, now):
        fashion_awards(game, seats, now)


def game_begin(now):
    game, seats, kind = pixel_room["game"], game_seats(), pixel_room["game"]["kind"]
    game["it"] = random.choice(game["joined"]) if kind in ("hide", "tag", "prop") else None
    game.update(phase="hiding" if kind == "hide" else "drawing" if kind == "prop" else "playing",
                until=now + (GAME_HIDE_SECONDS if kind == "hide" else pixel_prop.DRAW_SECONDS if kind == "prop"
                             else RACE_SECONDS if kind == "race" else PETRACE_SECONDS if kind == "petrace"
                             else APPLE_SECONDS if kind == "apples" else BALL_SECONDS if kind == "ball" else GAME_ROUND_SECONDS),
                motion={}, hidden={}, found=[], tags={}, grace=now + 3, started=now)
    teams = game_teams(game["joined"]) if kind == "ball" else {}
    if kind == "ball":
        game["teams"] = teams
    for i, seat in enumerate(game["joined"]):
        spot = seats[seat][1]
        spot.update(x=80 + i * 71 % 480, y=.55, rest=None)
        if seat == game["it"]:
            spot.update(x=160, y=.55)
        if kind == "race":          # everyone on the start line, each in a lane
            spot.update(x=RACE_START, y=round((i + .5) / len(game["joined"]), 2))
        if kind in STILL_GAMES:     # everyone in a row in the Park, so a solver (or the drawer) is easy to watch
            spot.update(x=round(30 + i * 260 / max(1, len(game["joined"]) - 1)), y=.3 + .5 * (i % 2))
        if kind == "ball":          # each team on its own side, behind the ball for the way it kicks
            team = teams[seat]
            slot = sum(1 for s in game["joined"][:i] if teams[s] == team)
            x, y = ball_spot(team, slot)
            spot.update(x=x, y=y)
        if kind == "fashion":       # the audience sits on both sides of the runway in the Park
            spot.update(**fashion_side(i))
        if kind == "petrace":       # the pals watch from behind the start line; their pets are in the lanes
            spot.update(x=12 + (i % 2) * 10, y=round((i + .5) / len(game["joined"]), 2))
        game["motion"][seat] = {"x": spot["x"], "y": spot["y"], "tx": spot["x"], "ty": spot["y"], "at": now}
    if kind == "race":
        game.update(light="green", light_until=now + random.uniform(*RACE_GREEN), done=[])
        room_event("game", message="🟢 Green light! Run to the flag!", moment="game", focus=game["host"])
    elif kind == "dance":
        game.update(round=0, score={}, frozen={})
        dance_round(game, now)
    elif kind == "code":
        game.update(round=0, score={}, ran={})
        code_round(game, now)
    elif kind == "draw":
        # Whoever drew longest ago (or never) draws first, so a big class takes turns across games.
        drew = pixel_room.setdefault("drew", {})
        order = sorted(game["joined"], key=lambda s: drew.get(seats[s][0], 0))[:DRAW_TURNS]
        game.update(round=0, score={}, order=order, used=[])
        draw_turn(game, now)
    elif kind == "apples":
        game.update(score={}, apples=[], apple_serial=0)
        for _ in range(APPLE_COUNT):
            game["apples"].append(game_apple(game))
        room_event("game", message="🍎 Apple grab! Walk onto apples. Golden ones are worth 3.", moment="game", focus=game["host"])
    elif kind == "ball":
        game.update(team_score={"blue": 0, "orange": 0}, goal_until=0, kick_at=0,
                    ball={"x": GAME_WIDTH / 2, "y": .55, "vx": 0, "vy": 0}, ball_at=now)
        room_event("game", message="⚽ Pal ball! Blue kicks right, Orange kicks left. Walk into the ball to kick it!", moment="game", focus=game["host"])
    elif kind == "petrace":
        game.update(pos={s: 0 for s in game["joined"]}, pace={s: random.uniform(*PETRACE_PACE) for s in game["joined"]},
                    done=[], cheer_at={}, tick_at=now)
        room_event("game", message="🐾 Pet race! Tap 📣 Cheer to help your pet run!", moment="game", focus=game["host"])
    elif kind == "fashion":
        theme = random.choice(FASHION_THEMES)
        game.update(phase="dressing", theme=theme, ready=[], until=now + FASHION_DRESS_SECONDS,
                    walk_len=fashion_walk_seconds(len(game["joined"])), walk_queue=[], walker=None,
                    walk_no=0, reactions={}, awards={}, walked=[], pose_stage=0, pose_at=0,
                    walk_until=0, walk_started=0)
        room_event("game", message=f"👗 Fashion show! Theme: {theme['icon']} {theme['words']}. Tap your things, then Ready!",
                   moment="game", focus=game["host"])
    elif kind == "prop":
        prop_begin(game, seats, now)
    else:
        room_event("game", message="🙈 Hide! The seeker is counting..." if kind == "hide" else "Tag! Run!", moment="game", focus=game["host"])


def dance_round(game, now):
    """A longer dance each round. It stays on the screen the whole time, so this is
    about following a sequence, not remembering one."""
    count = 3 + game["round"]
    game.update(seq=[random.choice(pixel.DANCE_MOVES) for _ in range(count)], progress={},
                show_until=now + DANCE_READY, until=now + DANCE_READY + 4 + 2 * count)
    room_event("game", message=f"Round {game['round'] + 1} of {DANCE_ROUNDS}: copy the dance!", moment="game", focus=game["host"])


def dance_tick(game, seats, now):
    done = [s for s in game["joined"] if game["progress"].get(s, 0) >= len(game["seq"])]
    if now < game["until"] and len(done) < len(game["joined"]):
        return
    for seat in done:
        game["score"][seat] = game["score"].get(seat, 0) + 1
    game["round"] += 1
    if game["round"] < DANCE_ROUNDS:
        dance_round(game, now)
        return
    best = max(game["score"].values(), default=0)
    winners = [s for s in game["joined"] if best and game["score"].get(s) == best]
    names = " and ".join(seats[s][1]["name"] for s in winners)
    game_finish(f"🪩 Top dancer{'s' if len(winners) > 1 else ''}: {names}!" if winners else "Good dancing, everyone!",
                reward=True, winners=winners)


def draw_turn(game, now):
    """The next pal draws a new secret word. The others pick it from a few pictures."""
    seat = game["order"][game["round"]]
    word = random.choice([w for w in pixel.GUESS_WORDS if w[0] not in game["used"]])
    game["used"].append(word[0])
    others = random.sample([w for w in pixel.GUESS_WORDS if w[0] != word[0]], pixel.DRAW_CHOICES - 1)
    choices = [w[0] for w in random.sample([word] + others, pixel.DRAW_CHOICES)]
    pair = game_seats().get(seat)
    if pair:
        pixel_room.setdefault("drew", {})[pair[0]] = now
    game.update(drawer=seat, word=word[0], choices=choices, board="." * pixel.DRAW_GRID ** 2, guessed=[], wrong={},
                pause_until=0, until=now + DRAW_SECONDS, round_at=now)
    name = pair[1]["name"] if pair else "A friend"
    room_event("game", message=f"🎨 Picture {game['round'] + 1} of {len(game['order'])}: {name} is drawing! Guess on the right.", moment="game", focus=game["host"])


def draw_tick(game, seats, now):
    if game["pause_until"]:
        if now < game["pause_until"]:
            return
        game["round"] += 1
        while game["round"] < len(game["order"]) and game["order"][game["round"]] not in game["joined"]:
            game["round"] += 1          # that drawer left
        if game["round"] < len(game["order"]):
            draw_turn(game, now)
            return
        best = max(game["score"].values(), default=0)
        winners = [s for s in game["joined"] if best and game["score"].get(s) == best]
        names = " and ".join(seats[s][1]["name"] for s in winners)
        game_finish(f"🎨 Top score: {names}!" if winners else "Lovely drawing, everyone!",
                    reward=True, winners=winners)
        return
    guessers = [s for s in game["joined"] if s != game["drawer"]]
    if now < game["until"] and game["drawer"] in game["joined"] and not all(s in game["guessed"] for s in guessers):
        return
    word = pixel.GUESS_BY_KEY[game["word"]]
    game.update(pause_until=now + DRAW_PAUSE, until=now + DRAW_PAUSE)
    room_event("game", message=f"It was {word[1]} {word[2]}! " + (f"{len(game['guessed'])} guessed it." if game["guessed"] else "Nobody guessed it this time."))


def draw_paint(game, seat, data):
    """The drawer colours one square, or rubs it out, or wipes the whole picture."""
    if seat != game["drawer"] or game["pause_until"]:
        return {"error": "It's not your turn to draw. Guess what it is!"}
    if data.get("wipe"):
        game["board"] = "." * pixel.DRAW_GRID ** 2
    else:
        cell, colour = data.get("cell"), data.get("colour")
        if not isinstance(cell, int) or isinstance(cell, bool) or not 0 <= cell < pixel.DRAW_GRID ** 2:
            return {"error": "bad"}
        if colour is None:
            ink = "."
        elif isinstance(colour, int) and not isinstance(colour, bool) and 0 <= colour < len(pixel.DRAW_COLOURS):
            ink = pixel.LETTERS[colour]
        else:
            return {"error": "bad"}
        game["board"] = game["board"][:cell] + ink + game["board"][cell + 1:]
    room_event("game", message="")      # wakes every screen, so the picture grows as it's drawn
    return {"ok": True}


def draw_guess(p, spot, game, word, now):
    seat = spot["seat"]
    if seat == game["drawer"]:
        return {"error": "You're drawing! Your friends are guessing."}
    if game["pause_until"] or seat in game["guessed"]:
        return {"ok": True, "right": seat in game["guessed"], "message": "Wait for the next picture!"}
    if word not in game["choices"]:
        return {"error": "bad"}
    if now < game["wrong"].get(seat, 0):
        return {"error": "Have another look first..."}
    if word != game["word"]:
        game["wrong"][seat] = now + DRAW_WRONG_WAIT
        return {"ok": True, "right": False, "message": "Not that one! Look again..."}
    rank = len(game["guessed"])
    points = DRAW_POINTS[rank] if rank < len(DRAW_POINTS) else 1
    game["guessed"].append(seat)
    game["score"][seat] = game["score"].get(seat, 0) + points
    game["score"][game["drawer"]] = game["score"].get(game["drawer"], 0) + 1      # a drawing friends can guess earns a point too
    room_event("game", message=f"⭐ {spot['name']} guessed it{' first' if not rank else ''}!")
    room_event("move", seat=seat, name="cheer")
    draw_tick(game, game_seats(), now)
    return {"ok": True, "right": True, "points": points, "message": f"⭐ Yes! +{points} points!"}


def code_round(game, now):
    """A new job for everyone, from the next list, so each round asks a bit more."""
    jobs = pixel.RACE_JOBS[game["round"]]
    job = random.choice(jobs)
    game.update(job=job, solved=[], bonus=[], codes={}, pause_until=0, reveal=None, round_at=now,
                until=now + CODE_SECONDS[game["round"]])
    room_event("game", message=f"💻 Round {game['round'] + 1} of {pixel.RACE_ROUNDS}: {job['job']}", moment="game", focus=game["host"])


def code_clean(code, job):
    """Whether a solver's code can be shown to everyone: every word in it is from
    the tap list or the job, unless the teacher lets students type their own."""
    if pixel_room["words"]:
        return True
    allowed = pixel.ROOM_SAYS | set(job.get("said", ())) | set(job.get("words", ()))
    words = re.findall(r'"([^"]*)"', code) + re.findall(r"'([^']*)'", code)
    return "#" not in code and all(w in allowed for w in words)


def code_tick(game, seats, now):
    if game["pause_until"]:
        if now >= game["pause_until"]:
            game["round"] += 1
            if game["round"] < pixel.RACE_ROUNDS:
                code_round(game, now)
                return
            best = max(game["score"].values(), default=0)
            winners = [s for s in game["joined"] if best and game["score"].get(s) == best]
            names = " and ".join(seats[s][1]["name"] for s in winners)
            game_finish(f"💻 Top coder{'s' if len(winners) > 1 else ''}: {names}!" if winners else "Good coding, everyone!",
                        reward=True, winners=winners)
            if winners:
                pixel_feed_add(f"💻 Code race: top coder{'s' if len(winners) > 1 else ''} {names}!")
        return
    if now < game["until"] and not all(s in game["solved"] for s in game["joined"]):
        return
    job, first = game["job"], game["solved"][0] if game["solved"] else None
    if first is not None and code_clean(game["codes"][first], job):
        game["reveal"] = {"by": seats[first][1]["name"] if first in seats else "A friend", "code": game["codes"][first]}
    else:
        game["reveal"] = {"by": "", "code": job["answer"]}
    game.update(pause_until=now + CODE_PAUSE, until=now + CODE_PAUSE)
    room_event("game", message=f"⚡ {game['reveal']['by']} was fastest! Look at the code." if game["reveal"]["by"]
               else "Time! Here's one way to code it.")


def race_bonus(job):
    """The bonus after solving: the whole job 2 times. Copying the lines again always works,
    and a loop round all of it is the neat way."""
    bonus = dict(job, want=job["want"] * 2)
    if job.get("said"):
        bonus["said"] = job["said"] * 2
    if job.get("notes"):
        bonus["notes"] = job["notes"] * 2
    return bonus


def code_spotlight(spot, job, steps, now, title, big):
    """A solver's pal does their code for everyone, and friends can clap."""
    allowed = pixel.ROOM_SAYS | set(job.get("said", ()))
    steps = [s for s in steps if s["do"] != "say" or pixel_room["words"] or s["text"] in allowed]
    lo, hi = room_span(spot)
    steps, spot["x"], ms = pixel.stage_move(steps, spot["x"], True, hi, min_x=lo)
    spot.update(rest=None, claps=0, move_until=now + ms / 1000 + .7)     # friends can clap while it plays
    room_event("mymove", seat=spot["seat"], by=spot["name"], title=title, steps=steps, loop=False, big=big, ms=ms)


def code_run(p, spot, game, data, now):
    seat = spot["seat"]
    if game["pause_until"]:
        return {"error": "Wait for the next job!"}
    if seat in game.get("bonus", ()):
        return {"ok": True, "solved": True, "bonus": True, "message": "🌟 Bonus done! Clap for your friends."}
    if now - game["ran"].get(seat, 0) < CODE_RUN_GAP:
        return {"error": "One moment..."}
    game["ran"][seat] = now
    code = data.get("code")
    if not isinstance(code, str) or len(code) > CODE_MAX:
        return {"error": "That code is too long for the race."}
    if seat in game["solved"]:                  # solved already: this run is for the bonus
        out = pixel.race_check(race_bonus(game["job"]), code)
        if not out["ok"]:
            return {"ok": True, "solved": True, "bonus": False, "message": out["message"].replace("The job wants", "The bonus wants"), "line": out["line"]}
        game.setdefault("bonus", []).append(seat)
        code_spotlight(spot, game["job"], out["steps"], now, "🌟 Bonus!", False)
        coins = pixel_pay(p, CODE_BONUS_COINS, play=False)
        pixel_save_soon()
        return {"ok": True, "solved": True, "bonus": True, "coins": coins,
                "message": f"🌟 Bonus! The whole job 2 times! +{coins} 🪙 Watch your pal."}
    out = pixel.race_check(game["job"], code)
    if not out["ok"]:
        return {"ok": True, "solved": False, "message": out["message"], "line": out["line"]}
    fastest = not game["solved"]
    game["solved"].append(seat)
    game["codes"][seat] = code
    game["score"][seat] = game["score"].get(seat, 0) + 1 + fastest
    code_spotlight(spot, game["job"], out["steps"], now, "⚡ Solved it first!" if fastest else "⭐ Solved it!", fastest)
    room_event("game", message=f"⚡ {spot['name']} solved it first!" if fastest else f"⭐ {spot['name']} solved it!")
    coins = pixel_pay(p, CODE_SOLVE_COINS, play=False)
    power_charge(p, "code")
    day_job(p, "code")
    pixel_save_soon()
    code_tick(game, game_seats(), now)
    return {"ok": True, "solved": True, "fastest": fastest, "coins": coins,
            "message": f"{'⚡ First! ' if fastest else ''}⭐ You solved it! +{coins} 🪙 Watch your pal."}


def race_tick(game, seats, now):
    for seat in game["joined"]:
        if seat not in game["done"] and game["motion"][seat]["x"] >= RACE_END:
            game["done"].append(seat)
            name = seats[seat][1]["name"]
            room_event("game", message=f"🏁 {name} is first!" if len(game["done"]) == 1 else f"{name} made it!")
    if now >= game["until"] or all(s in game["done"] for s in game["joined"]):
        first = game["done"][:1]
        game_finish(f"🏁 {seats[first[0]][1]['name']} won the race!" if first else "Time! Nobody reached the flag this time.",
                    reward=True, winners=first)
    elif now >= game["light_until"]:
        red = game["light"] == "green"
        game.update(light="red" if red else "green", grace=now + RACE_GRACE,
                    light_until=now + random.uniform(*(RACE_RED if red else RACE_GREEN)))
        room_event("game", message="🔴 Red light! Freeze!" if red else "🟢 Green light! Go!")
    elif game["light"] == "red" and now >= game["grace"]:
        for seat in game["joined"]:
            m = game["motion"][seat]
            if seat not in game["done"] and game_distance(m, {"x": m["tx"], "y": m["ty"]}) > 1:
                m["x"] = max(RACE_START, m["x"] - RACE_BACK)
                m.update(tx=m["x"], ty=m["y"])
                seats[seat][1].update(x=m["x"])
                room_event("game", message=f"Oops! {seats[seat][1]['name']} moved on red. Back a bit!")


def petrace_tick(game, seats, now):
    """The pets run on their own, each a little faster or slower now and then. First to the flag wins."""
    dt, game["tick_at"] = min(1, max(0, now - game["tick_at"])), now
    for seat in game["joined"]:
        if seat in game["done"]:
            continue
        if random.random() < dt * .5:           # a new burst of speed, or a little rest
            game["pace"][seat] = random.uniform(*PETRACE_PACE)
        game["pos"][seat] = min(1, game["pos"].get(seat, 0) + game["pace"].get(seat, PETRACE_PACE[0]) * dt)
        if game["pos"][seat] >= 1:
            game["done"].append(seat)
            pet = (seats[seat][1].get("pet") or {}).get("name", "A pet")
            name = seats[seat][1]["name"]
            room_event("game", message=f"🏁 {pet} ({name}) wins!" if len(game["done"]) == 1 else f"🐾 {pet} made it!")
    if now >= game["until"] or all(s in game["done"] for s in game["joined"]):
        first = game["done"][:1]
        pet = (seats[first[0]][1].get("pet") or {}).get("name", "A pet") if first else ""
        game_finish(f"🏁 {pet} won the Pet race! Every pet gets a 🎀 ribbon." if first else "Time! Every pet gets a 🎀 ribbon for running.",
                    reward=True, winners=first)


def apples_tick(game, seats, now):
    """Pals pick up apples by walking onto them, and a new one grows when one is taken."""
    if now >= game["until"]:
        best = max(game["score"].values(), default=0)
        winners = [s for s in game["joined"] if best and game["score"].get(s) == best]
        names = " and ".join(seats[s][1]["name"] for s in winners)
        game_finish(f"🍎 Most apples: {names}!" if winners else "🍎 Time! Nobody grabbed an apple.",
                    reward=True, winners=winners)
        return
    for seat in game["joined"]:
        motion = game["motion"].get(seat)
        if not motion:
            continue
        apple = next((a for a in game["apples"] if game_distance(motion, a) < APPLE_REACH), None)
        if not apple:
            continue
        game["apples"].remove(apple)
        points = APPLE_GOLD_WORTH if apple["gold"] else APPLE_WORTH
        game["score"][seat] = game["score"].get(seat, 0) + points
        pair = seats.get(seat)
        if pair:
            day_job(players.get(pair[0]), "apples")
        game["apples"].append(game_apple(game))
        if apple["gold"]:       # only golden ones are news: a tip for every apple would pop up every second
            room_event("game", message=f"⭐ {seats[seat][1]['name']} grabbed a golden apple! +{APPLE_GOLD_WORTH}")


def ball_tick(game, seats, now):
    """Pal ball: pals kick the ball by walking into it, friction slows it, and goals score."""
    if now >= game["until"]:
        blue, orange = game["team_score"].get("blue", 0), game["team_score"].get("orange", 0)
        if blue == orange:
            game_finish(f"⚽ Draw! 🔵 Blue {blue} — {orange} 🟠 Orange. Everyone shares the win!",
                        reward=True, winners=list(game["joined"]))
        else:
            team = "blue" if blue > orange else "orange"
            winners = [s for s in game["joined"] if game["teams"].get(s) == team]
            if winners:
                names = " and ".join(seats[s][1]["name"] for s in winners)
                game_finish(f"⚽ 🔵 Blue {blue} — {orange} 🟠 Orange! {names} win{'s' if len(winners) == 1 else ''}!",
                            reward=True, winners=winners)
            else:       # the team that scored has left: still pay the round, but no winner this time
                game_finish(f"⚽ 🔵 Blue {blue} — {orange} 🟠 Orange! That team has left, so no winner this time.",
                            reward=True)
        return
    if game.get("goal_until"):
        if now < game["goal_until"]:
            return                                  # the ball rests in the goal for a moment
        game.update(goal_until=0, ball_at=now, ball={"x": GAME_WIDTH / 2, "y": .55, "vx": 0, "vy": 0})
        return
    ball = game["ball"]
    # A pal who is walking into the ball kicks it away from themselves.
    if now >= game.get("kick_at", 0):
        for seat in game["joined"]:
            motion = game["motion"].get(seat)
            if not motion or game_distance(motion, {"x": motion["tx"], "y": motion["ty"]}) <= 1.5:
                continue
            if game_distance(motion, ball) >= BALL_REACH:
                continue
            # Kick the way the pal is walking: that is away from them when they run into the
            # ball, and it still works when one big server step takes them past it.
            dx, dy = motion["tx"] - motion["x"], (motion["ty"] - motion["y"]) * pixel.GROUND_DEEP
            far = math.hypot(dx, dy)
            if far < .01:
                dx, dy = ball["x"] - motion["x"], (ball["y"] - motion["y"]) * pixel.GROUND_DEEP
                far = math.hypot(dx, dy) or 1
            ball["vx"], ball["vy"] = dx / far * BALL_KICK, dy / far * BALL_KICK / pixel.GROUND_DEEP
            ball["x"] += dx / far * 2          # a little separation, so it leaves the pal
            ball["y"] += dy / far * 2 / pixel.GROUND_DEEP
            game["kick_at"] = now + BALL_KICK_GAP
            break
    dt = max(0, min(.5, now - game.get("ball_at", now)))
    game["ball_at"] = now
    if dt:
        drag = math.exp(-BALL_FRICTION * dt)
        ball["vx"] *= drag
        ball["vy"] *= drag
        if abs(ball["vx"]) < BALL_STOP:
            ball["vx"] = 0
        if abs(ball["vy"]) * pixel.GROUND_DEEP < BALL_STOP:
            ball["vy"] = 0
        ball["x"] += ball["vx"] * dt
        ball["y"] += ball["vy"] * dt
    if ball["y"] < BALL_TOP:
        ball["y"], ball["vy"] = BALL_TOP, abs(ball["vy"]) * BALL_BOUNCE
    elif ball["y"] > BALL_BOTTOM:
        ball["y"], ball["vy"] = BALL_BOTTOM, -abs(ball["vy"]) * BALL_BOUNCE
    # The right goal is Blue's (Blue kicks right); the left goal is Orange's.
    mouth = BALL_GOAL_TOP <= ball["y"] <= BALL_GOAL_BOTTOM
    team = "orange" if ball["x"] <= BALL_GOAL_AT and mouth else "blue" if ball["x"] >= GAME_WIDTH - BALL_GOAL_AT and mouth else None
    if team:
        game["team_score"][team] = game["team_score"].get(team, 0) + 1
        for scoring in game["joined"]:          # a goal counts for every player on that team
            if game["teams"].get(scoring) == team:
                pair = seats.get(scoring)
                if pair:
                    day_job(players.get(pair[0]), "ball")
        game["goal_until"] = now + BALL_GOAL_PAUSE
        ball["vx"] = ball["vy"] = 0
        blue, orange = game["team_score"].get("blue", 0), game["team_score"].get("orange", 0)
        room_event("game", message=f"⚽ GOAL for {'🔵 Blue' if team == 'blue' else '🟠 Orange'}! 🔵 {blue} — {orange} 🟠 Get ready for the next kick!",
                   moment="goal", x=round(ball["x"], 1), y=round(ball["y"], 2))
        return
    # Outside a goal, the ends of the world bounce the ball back into play.
    if ball["x"] < BALL_WALL:
        ball["x"], ball["vx"] = BALL_WALL, abs(ball["vx"]) * BALL_BOUNCE
    elif ball["x"] > GAME_WIDTH - BALL_WALL:
        ball["x"], ball["vx"] = GAME_WIDTH - BALL_WALL, -abs(ball["vx"]) * BALL_BOUNCE


def game_tick(now):
    game = pixel_room.get("game")
    if not game:
        return
    if game["phase"] == "results":
        if now >= game["until"]:
            pixel_room["game"] = None
            room_event("game", message="Ready for another round?")
        return
    seats = game_seats()
    game["joined"] = [s for s in game["joined"] if s in seats]
    if "done" in game:                  # a racer who left is not waiting at the flag any more
        game["done"] = [s for s in game["done"] if s in game["joined"]]
    if not game["joined"]:
        game_finish("Everyone left. Start a new game when friends return.")
        return
    if game["host"] not in game["joined"]:
        game["host"] = game["joined"][0]
    if game["phase"] == "lobby":
        if now >= game["until"]:
            if len(game["joined"]) < 2:
                game_finish("Not enough players this time. Invite a friend and try again!")
            else:
                game_begin(now)
        return
    if (len(game["joined"]) < 2 and game["kind"] != "fashion") or (game["kind"] in ("hide", "tag", "prop") and game["it"] not in game["joined"]):
        game_finish("A player left. Let's start a fresh round!")
        return
    for seat, motion in game["motion"].items():
        if seat not in seats or seat not in game["joined"]:
            continue
        dt = max(0, now - motion["at"])
        distance = game_distance(motion, {"x": motion["tx"], "y": motion["ty"]})
        step = min(1, GAME_SPEED * dt / distance) if distance else 0
        motion["x"] += (motion["tx"] - motion["x"]) * step
        motion["y"] += (motion["ty"] - motion["y"]) * step
        motion["at"] = now
        seats[seat][1].update(x=motion["x"], y=motion["y"])
    if game["kind"] == "race":
        race_tick(game, seats, now)
        return
    if game["kind"] == "dance":
        dance_tick(game, seats, now)
        return
    if game["kind"] == "code":
        code_tick(game, seats, now)
        return
    if game["kind"] == "draw":
        draw_tick(game, seats, now)
        return
    if game["kind"] == "apples":
        apples_tick(game, seats, now)
        return
    if game["kind"] == "ball":
        ball_tick(game, seats, now)
        return
    if game["kind"] == "fashion":
        fashion_tick(game, seats, now)
        return
    if game["kind"] == "petrace":
        petrace_tick(game, seats, now)
    if game["kind"] == "prop":
        prop_tick(game, seats, now)
        return
    if game["phase"] == "hiding":
        if now >= game["until"]:
            game.update(phase="playing", until=now + GAME_ROUND_SECONDS)
            # Hiders stay in place while the seeker searches.
            for m in game["motion"].values():
                m.update(tx=m["x"], ty=m["y"])
            room_event("game", message="Ready or not! The seeker is coming.")
        return
    if now >= game["until"]:
        if game["kind"] == "hide":
            left = len([s for s in game["joined"] if s != game["it"] and s not in game["found"]])
            game_finish(f"Time! {left} hider{'s' if left != 1 else ''} stayed hidden!", reward=True)
        else:
            game_finish("Great chasing! Tag round finished.", reward=True)
        return
    if game["kind"] == "tag" and now >= game["grace"]:
        chaser = game["motion"][game["it"]]
        target = next((s for s in game["joined"] if s != game["it"] and game_distance(chaser, game["motion"][s]) < 22), None)
        if target is not None:
            old = game["it"]
            game["tags"][old] = game["tags"].get(old, 0) + 1
            game.update(it=target, grace=now + 3)
            room_event("game", message=seats[target][1]["name"] + " is it! 3-second head start.")
    elif game["kind"] == "hide":
        for seat in game["joined"]:
            if seat != game["it"] and seat not in game["hidden"] and seat not in game["found"]:
                if game_distance(game["motion"][seat], game["motion"][game["it"]]) < 24:
                    game["found"].append(seat)
                    room_event("game", message=seats[seat][1]["name"] + " was spotted!")
        if all(s == game["it"] or s in game["found"] for s in game["joined"]):
            game_finish("The seeker found everyone!", reward=True)


def game_action(p, spot, data):
    game, now, seat = pixel_room.get("game"), time.time(), spot["seat"]
    action = data.get("action")
    if action == "create":
        if game:
            return {"error": "There's already a round. Join it or wait for the next one."}
        if pixel_room.get("wedding"):
            return {"error": "A wedding is on right now. Wait for it to finish."}
        if pixel_room.get("birthday"):
            return {"error": "A birthday party is on right now. Play after the song!"}
        kind = data.get("kind")
        if kind not in GAME_KINDS:
            return {"error": "Choose a game to play."}
        if kind == "petrace" and not spot.get("pet"):
            return {"error": "🐾 Take a pet out in 🐾 Pets first. Then it can race!"}
        if spot["loc"]:
            return {"error": "Step outside to start a game!"}
        pixel_room["game_serial"] += 1
        pixel_room["game"] = {"id": pixel_room["game_serial"], "kind": kind, "phase": "lobby", "host": seat,
                              "joined": [seat], "until": now + GAME_JOIN_SECONDS, "rewards": {}}
        room_event("game", message=f"🎮 {spot['name']} started {GAME_TITLES[kind]}! Tap the yellow bar above to join.", moment="game", focus=seat)
    elif not game:
        return {"error": "This round has ended."}
    elif action == "join" and (game["phase"] == "lobby" or (game["kind"] in STILL_GAMES and game["phase"] == "playing")):
        if spot["loc"]:
            return {"error": "Step outside to join the game!"}
        if game["kind"] == "petrace" and not spot.get("pet"):
            return {"error": "🐾 Take a pet out in 🐾 Pets first. Then it can race!"}
        if seat not in game["joined"]:
            game["joined"].append(seat)
            if game["phase"] == "playing":      # a Code race can be joined late: stand at the end of the row
                spot.update(x=290 if len(game["joined"]) % 2 else 270, y=.55, rest=None)
                game["motion"][seat] = {"x": spot["x"], "y": spot["y"], "tx": spot["x"], "ty": spot["y"], "at": now}
            room_event("game", message=spot["name"] + " joined the game!")
    elif action == "leave":
        if seat in game["joined"]:
            game["joined"].remove(seat)
            room_event("game", message=spot["name"] + " left the game.")
            game_tick(now)
    elif seat not in game["joined"]:
        return {"error": "Join the next round to play."}
    elif game["kind"] == "prop" and action in PROP_ACTIONS:
        return prop_action(p, spot, game, action, data, now)
    elif action == "start" and game["phase"] == "lobby" and seat == game["host"]:
        if len(game["joined"]) < 2:
            return {"error": "Wait for at least one friend to join."}
        game_begin(now)
    elif action == "ready" and game["kind"] == "fashion" and game["phase"] == "dressing":
        if seat not in game["ready"]:
            game["ready"].append(seat)
            room_event("game", message=f"⭐ {spot['name']} is ready!")
        if all(s in game["ready"] for s in game["joined"]):
            fashion_runway(game, now)
            return {"ok": True, "message": "🎉 Everyone is ready! The runway is starting!"}
        return {"ok": True, "message": "⭐ You're ready! Wait for your friends."}
    elif action == "cheer" and game["kind"] == "petrace" and game["phase"] == "playing":
        at = game["cheer_at"]
        if now - at.get(seat, 0) >= PETRACE_CHEER_GAP and seat not in game["done"]:
            at[seat] = now
            game["pos"][seat] = min(1, game["pos"][seat] + PETRACE_CHEER)
            room_event("pettrick", seat=seat, name="hop")
        return {"ok": True}
    elif action == "ready" and game["kind"] == "fashion" and game["phase"] == "runway":
        return {"error": "The runway has started! Watch your friends."}
    elif action == "react" and game["kind"] == "fashion" and game["phase"] == "runway":
        emoji = data.get("emoji")
        if emoji not in FASHION_REACTIONS:
            return {"error": "bad"}
        walker = game.get("walker")
        if walker is None:
            return {"error": "Wait for the next walker!"}
        if seat == walker:
            return {"error": "You're on the runway! Show everyone your look!"}
        at = game.setdefault("react_at", {})
        if now - at.get(seat, 0) < FASHION_REACT_GAP:
            return {"ok": True}
        at[seat] = now
        game["reactions"].setdefault(walker, {e: 0 for e in FASHION_REACTIONS})[emoji] += 1
        room_event("react", seat=walker, emoji=emoji)
        return {"ok": True}
    elif action == "step" and game["kind"] == "dance" and game["phase"] == "playing" and data.get("name") in pixel.DANCE_MOVES:
        at = game["progress"].get(seat, 0)
        if now < game["show_until"]:
            return {"error": "Get ready... wait for GO!"}
        if now < game["frozen"].get(seat, 0):
            return {"error": "Wait a moment, then tap the lit-up move."}
        if at >= len(game["seq"]):
            return {"ok": True, "message": "You did the whole dance! Wait for the next round."}
        if game["seq"][at] != data["name"]:
            game["frozen"][seat] = now + DANCE_FREEZE
            return {"ok": True, "message": "Not that one! Tap the lit-up move."}
        game["progress"][seat] = at + 1
        room_event("move", seat=seat, name=data["name"])
        if at + 1 == len(game["seq"]):
            room_event("game", message=f"⭐ {spot['name']} did the whole dance!")
        game_tick(now)
    elif action == "run" and game["kind"] == "code" and game["phase"] == "playing":
        return code_run(p, spot, game, data, now)
    elif action == "paint" and game["kind"] == "draw" and game["phase"] == "playing":
        return draw_paint(game, seat, data)
    elif action == "guess" and game["kind"] == "draw" and game["phase"] == "playing":
        return draw_guess(p, spot, game, data.get("word"), now)
    elif action in ("hide", "search"):
        cover = next((c for c in GAME_COVER if c["key"] == data.get("cover")), None)
        hiding = action == "hide"
        if not cover or (hiding and (game["kind"] != "hide" or game["phase"] != "hiding" or seat == game["it"])) or (not hiding and (game["kind"] != "hide" or game["phase"] != "playing" or seat != game["it"])):
            return {"error": "Not now! Look at Games on the right to see what to do."}
        if game_distance(game["motion"][seat], cover) > 32:
            return {"error": "Walk closer to that hiding place first."}
        if hiding:
            game["hidden"][seat] = cover["key"]
            game["motion"][seat].update(x=cover["x"], y=cover["y"], tx=cover["x"], ty=cover["y"])
            spot.update(x=cover["x"], y=cover["y"])
            room_event("game", message="")  # Wake browsers without revealing the hiding spot.
        else:
            if now < game.get("search_at", 0):
                return {"error": "Give that search a moment!"}
            game["search_at"] = now + 1
            caught = [s for s in game["joined"] if game["hidden"].get(s) == cover["key"] and s not in game["found"]]
            game["found"].extend(caught)
            message = "Found " + ", ".join(game_seats()[s][1]["name"] for s in caught) + "!" if caught else "Nobody here. Try another hiding place!"
            room_event("game", message=message)
            game_tick(now)
            return {"ok": True, "message": message}
    else:
        return {"error": "Not in this game! Look at Games on the right to see what to do."}
    return {"ok": True}


# ---- Prop Hunt: hiders draw a disguise and stand still as it, among look-alikes ----------
# The server keeps which prop is a friend. Browsers only get a shuffled list of props with
# no seats or names until the round is over, so nobody's screen can give a hider away.
PROP_ACTIONS = ("draft", "freeze", "unfreeze", "decoy", "check", "squeak")


def prop_new_id(game):
    used = {q["id"] for q in game["props"] + game["caught"]} | set(game["checked"])
    while True:
        pid = random.randint(10, 99999)
        if pid not in used:
            return pid


def prop_begin(game, seats, now):
    hiders = [s for s in game["joined"] if s != game["it"]]
    game.update(props=[], caught=[], drafts={}, frozen={}, decoy=None, squeaks={}, squeak_at={},
                checked=[], check_at=0, seek_at=0, fallback=[], reveal=[])
    for d in pixel_prop.pick_decoys(pixel_class.get("prop_pool", []), pixel_prop.decoy_count(len(hiders))):
        game["props"].append(dict(d, id=prop_new_id(game), kind="decoy"))
    room_event("game", message="Draw your disguise! Then walk to a good spot and press Become it!")


def prop_of(game, seat):
    pid = game.get("frozen", {}).get(seat)
    return next((q for q in game.get("props", []) if q["id"] == pid), None)


def prop_unfreeze(game, seat):
    pid = game.get("frozen", {}).pop(seat, None)
    if pid is not None:
        game["props"] = [q for q in game["props"] if q["id"] != pid]


def prop_freeze(game, seat, pal):
    prop_unfreeze(game, seat)
    m = game["motion"][seat]
    m.update(tx=m["x"], ty=m["y"])
    pid = prop_new_id(game)
    game["props"].append({"id": pid, "x": round(m["x"]), "y": round(m["y"], 2), "pal": pal, "kind": "hider", "seat": seat, "name": ""})
    game["frozen"][seat] = pid


def prop_seek(game, now):
    """Drawing time is over: anyone not hidden yet freezes where they are, the seeker's
    decoy goes out somewhere, and the props are shuffled so their order says nothing."""
    pool = pixel_class.get("prop_pool", [])
    for seat in game["joined"]:
        if seat == game["it"] or seat in game["frozen"]:
            continue
        pal = game["drafts"].get(seat)
        if not pal or pixel_prop.squares(pal) < pixel_prop.MIN_SQUARES:
            pal = pixel_prop.look_alike(pool, game["motion"][seat]["x"])["pal"]
            game["fallback"].append(seat)
        prop_freeze(game, seat, pal)
    if game["decoy"]:
        game["props"].append({"id": prop_new_id(game), "x": random.randint(24, GAME_WIDTH - 24), "y": round(random.uniform(.05, .95), 2),
                              "pal": game["decoy"], "kind": "seeker", "name": ""})
    random.shuffle(game["props"])
    for m in game["motion"].values():
        m.update(tx=m["x"], ty=m["y"])
    game.update(phase="playing", until=now + pixel_prop.SEEK_SECONDS, seek_at=now)
    room_event("game", message="Ready or not! The seeker is coming. Which props are really friends?")


def prop_tick(game, seats, now):
    hiders = [s for s in game["joined"] if s != game["it"]]
    game["props"] = [q for q in game["props"] if q["kind"] != "hider" or q["seat"] in hiders]
    if game["phase"] == "drawing":
        if now >= game["until"] or (all(s in game["frozen"] for s in hiders) and game["decoy"] is not None):
            prop_seek(game, now)
        return
    left = [s for s in hiders if s not in game["found"]]
    if not left:
        prop_finish(game, seats, "🔎 The seeker found everyone!", [game["it"]])
    elif now >= game["until"]:
        prop_finish(game, seats, "Time! " + " and ".join(seats[s][1]["name"] for s in left) + " stayed hidden!", left)


def prop_finish(game, seats, message, winners):
    """The big reveal: every friend's disguise gets their name, their pal steps out next to
    it, and the disguises go into the look-alike pool for later rounds."""
    pool = pixel_class.setdefault("prop_pool", [])
    for q in game["props"] + game["caught"]:
        if q["kind"] == "decoy":
            continue
        seat = q.get("seat", game["it"])
        pair = seats.get(seat)
        game["reveal"].append({"id": q["id"], "by": pair[1]["name"] if pair else "A friend", "seeker": q["kind"] == "seeker",
                               "found": seat in game["found"], "squeaks": game["squeaks"].get(seat, 0), "pal": q["pal"]})
        if not pair:
            continue
        if seat not in game["fallback"]:
            pixel_prop.pool_add(pool, q["pal"], q["x"])
            p = players.get(pair[0])
            if p:
                pixel_entry(p)["prop_last"] = q["pal"]
        if q["kind"] == "hider":
            pair[1].update(x=min(GAME_WIDTH - 8, q["x"] + 22), y=q["y"])
    game_finish(message, reward=True, winners=winners)
    game["until"] = time.time() + pixel_prop.RESULTS_SECONDS


def prop_action(p, spot, game, action, data, now):
    seat = spot["seat"]
    seeker, drawing = seat == game["it"], game["phase"] == "drawing"
    if game["phase"] not in ("drawing", "playing"):
        return {"error": "Wait for the round to start."}
    if action in ("draft", "freeze", "decoy"):
        if not drawing:
            return {"error": "Drawing time is over. Now it's time to seek!"}
        if action == "decoy" and not seeker:
            return {"error": "Only the seeker puts out a decoy."}
        if action == "freeze" and seeker:
            return {"error": "You're the seeker! Draw a decoy instead."}
        if action == "decoy" and data.get("skip"):
            game["decoy"] = False
            room_event("game", message="")
            game_tick(now)
            return {"ok": True}
        pal = pixel_prop.clean(data.get("drawing"))
        if not pal:
            return {"error": "That drawing didn't come through. Please try again."}
        if action == "draft":
            game["drafts"][seat] = pal
            return {"ok": True}
        if pixel_prop.squares(pal) < pixel_prop.MIN_SQUARES:
            return {"error": f"Draw a little more first: at least {pixel_prop.MIN_SQUARES} squares."}
        if action == "decoy":
            game["decoy"] = pal
            message = "Your decoy is ready! It goes out when the seeking starts."
        else:
            game["drafts"][seat] = pal
            prop_freeze(game, seat, pal)
            message = "You're a prop! Stay still. If you walk, you turn back into you."
        room_event("game", message="")      # wakes every screen, says nothing about where
        game_tick(now)
        return {"ok": True, "message": message}
    if action == "unfreeze":
        if not drawing or seeker:
            return {"error": "You can't do that right now."}
        prop_unfreeze(game, seat)
        room_event("game", message="")
        return {"ok": True}
    if action == "check":
        if not seeker or drawing:
            return {"error": "Only the seeker checks props, once the seeking starts."}
        if now < game["check_at"] and not no_wait(p):
            return {"error": "Wait a moment, then check another prop."}
        q = next((q for q in game["props"] if q["id"] == data.get("piece")), None)
        if not q:
            return {"error": "That prop isn't there any more."}
        if game_distance(game["motion"][seat], q) > pixel_prop.CHECK_REACH:
            return {"error": "Walk closer to that prop first."}
        if q["kind"] == "hider":
            game["found"].append(q["seat"])
            game["frozen"].pop(q["seat"], None)
            m = game["motion"][q["seat"]]          # step out beside the prop, not onto the seeker
            m["x"] = m["tx"] = min(GAME_WIDTH - 8, q["x"] + 24)
            game["props"].remove(q)
            game["caught"].append(q)
            name = game_seats()[q["seat"]][1]["name"]
            room_event("propfound", loc=0, piece=q["id"])
            room_event("game", message=f"🎉 Found {name}!")
            game_tick(now)
            return {"ok": True, "found": True, "message": f"You found {name}!"}
        game["check_at"] = now + pixel_prop.CHECK_PAUSE
        if q["id"] not in game["checked"]:
            game["checked"].append(q["id"])
        what = "your own decoy" if q["kind"] == "seeker" else "a " + (q.get("name") or "prop")
        return {"ok": True, "found": False, "message": f"Nope! Just {what}. Try another one."}
    # squeak
    q = prop_of(game, seat)
    if drawing or seeker or not q:
        return {"error": "You can squeak once you're a hidden prop and the seeking has started."}
    if now < game["squeak_at"].get(seat, 0):
        return {"error": "Shh! Wait a moment before you squeak again."}
    game["squeak_at"][seat] = now + (0 if no_wait(p) else pixel_prop.SQUEAK_GAP)
    n = game["squeaks"][seat] = game["squeaks"].get(seat, 0) + 1
    steps = pixel_prop.squeak_steps(pixel_entry(p).get("squeak"), q["pal"], pixel_room["words"])
    room_event("squeak", loc=0, piece=q["id"], steps=steps)
    coins = pixel_pay(p, 1) if n <= pixel_prop.SQUEAK_PAID else 0
    pixel_save_soon()
    return {"ok": True, "coins": coins, "wait": 0 if no_wait(p) else pixel_prop.SQUEAK_GAP,
            "message": f"Squeak! +{coins} 🪙 for being brave!" if coins else "Squeak! So brave!"}


def prop_view(game, you):
    """What one screen may know. The seeker and the class screen see no props while
    everyone draws, so nobody can watch where a new one pops up."""
    now, phase = time.time(), game["phase"]
    seeker = you is not None and you == game.get("it")
    out = {"mine": game.get("frozen", {}).get(you), "fallback": you in game.get("fallback", []),
           "frozen_count": len(game.get("frozen", {})), "hiders": len(game["joined"]) - 1,
           "decoy_done": game.get("decoy") is not None, "squeaks": game.get("squeaks", {}).get(you, 0),
           "squeak_wait": max(0, game.get("squeak_at", {}).get(you, 0) - now)}
    if phase == "lobby":
        return out
    if phase == "drawing":
        shown = [] if seeker or you is None else [q for q in game["props"] if q["kind"] == "decoy" or q.get("seat") == you]
    elif phase == "playing":
        shown = game["props"]
    else:
        shown = game["props"] + game["caught"]
    out["props"] = [{"id": q["id"], "x": q["x"], "y": q["y"], "pal": q["pal"]} for q in shown]
    if seeker and phase == "playing":
        out.update(checked=game["checked"], check_wait=max(0, game["check_at"] - now))
        left = [q for q in game["props"] if q["kind"] == "hider"]
        if left and now >= game["seek_at"] + pixel_prop.SEEK_SECONDS / 2:
            out["heat"] = pixel_prop.heat(min(game_distance(game["motion"][you], q) for q in left))
    if phase == "results":
        out["reveal"] = game.get("reveal", [])
    return out


def prop_keep(p):
    """Saves this student's last disguise (or decoy) to their drawings."""
    entry = pixel_entry(p)
    pal = entry.get("prop_last")
    if not pal:
        return {"error": "There's no disguise to keep yet. Play a round of Prop Hunt first!"}
    pal_now = pixel_pal(entry)
    if pal_now is not pixel.PIP:
        entry["pal"] = pal_now["key"]       # the newest drawing plays you, so keep today's pal
    keys = {d["key"] for d in entry["drawings"]}
    key = next(k for k in (f"prop{n}" for n in range(1, 10000)) if k not in keys)
    error = pixel.save_drawing(entry["drawings"], {"key": key, "title": "My disguise", "size": pal["size"], "speed": 6,
                                                   "palette": pal["palette"], "frames": pal["frames"], "names": [""]})
    if error == "full":
        return {"error": f"Your drawings are full ({pixel.MAX_DRAWINGS}). Delete one in 🎨 Draw, then press Keep again."}
    if error:
        return {"error": "That disguise couldn't be saved."}
    entry.pop("prop_last", None)
    pixel_save_soon()
    return {"ok": True, "key": key}


def game_walk(spot, data):
    game, seat = pixel_room["game"], spot["seat"]
    if game["kind"] == "hide" and ((game["phase"] == "hiding" and seat == game["it"]) or (game["phase"] == "playing" and seat != game["it"])):
        return {"error": "Keep counting!" if seat == game["it"] else "Stay in your hiding place until the round ends."}
    if game["kind"] == "dance":
        return {"error": "Stay on the dance floor! Tap the moves instead."}
    if game["kind"] == "code":
        return {"error": "Stay in your place! Code your pal instead."}
    if game["kind"] == "draw":
        return {"error": "Stay here! Draw or guess on the right."}
    if game["kind"] == "fashion":
        return {"error": "Stay for the fashion show! Pick your look on the right."}
    if game["kind"] == "prop":
        if seat == game["it"] and game["phase"] == "drawing":
            return {"error": "Keep drawing your decoy! You can walk when the seeking starts."}
        if seat != game["it"] and game["phase"] == "playing" and seat not in game["found"]:
            return {"error": "Stay still! You're a prop now. Feeling brave? Press Squeak!"}
        prop_unfreeze(game, seat)
    if game["kind"] == "race" and seat in game["done"]:
        return {"error": "You made it! Cheer for your friends."}
    x, y = data.get("x"), data.get("y")
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in (x, y)):
        return {"error": "Choose a place on the map."}
    if game["kind"] == "race":
        x = min(x, game["motion"][seat]["x"] + RACE_STEP)
    game["motion"][seat].update(tx=max(8, min(GAME_WIDTH - 8, x)), ty=max(0, min(1, y)))
    game["hidden"].pop(seat, None)
    room_event("game", message="")
    return {"ok": True}


def game_view(you):
    game = pixel_room.get("game")
    if not game:
        return None
    out = {k: game[k] for k in ("id", "kind", "phase", "host", "joined", "until")}
    out.update(now=time.time(), it=game.get("it"), found=game.get("found", []), tags=game.get("tags", {}),
               grace=game.get("grace", 0), message=game.get("message", ""),
               hiding=game.get("hidden", {}).get(you), reward=game["rewards"].get(you),
               light=game.get("light"), done=game.get("done", []), finish=RACE_END,
               seq=game.get("seq"), step=game.get("progress", {}).get(you, 0), round=game.get("round", 0),
               score=game.get("score", {}).get(you, 0), ready=game.get("show_until", 0))
    if game["kind"] == "code" and game.get("job"):
        job = game["job"]
        out.update(job={"job": job["job"], "icons": pixel.race_icons(job["want"], job.get("notes")),
                        "chips": job.get("chips", []), "loops": job.get("loops", 0), "hint": job["answer"]},
                   solved=game["solved"], bonus=game.get("bonus", []),
                   bonus_icons=pixel.race_icons(job["want"] * 2, (job.get("notes") or []) * 2),
                   pause=game["pause_until"], reveal=game["reveal"], rounds=pixel.RACE_ROUNDS,
                   round_at=game["round_at"], answer_after=CODE_ANSWER_AFTER,
                   mine=game["codes"].get(you, ""))
    if game["kind"] == "draw" and game.get("word"):
        shown = you == game["drawer"] or game["pause_until"]       # the word is a secret until the picture is over
        out.update(drawer=game["drawer"], board=game["board"], grid=pixel.DRAW_GRID, colours=pixel.DRAW_COLOURS,
                   choices=[pixel.GUESS_BY_KEY[k] for k in game["choices"]], word=pixel.GUESS_BY_KEY[game["word"]] if shown else None,
                   guessed=game["guessed"], wrong=game["wrong"].get(you, 0), pause=game["pause_until"],
                   turns=len(game["order"]), round_at=game["round_at"], scores=game["score"])
    if game["kind"] == "apples":
        # The whole game view travels with every room update, so the apples need no extra sync key.
        out.update(apples=game.get("apples", []), scores=game.get("score", {}))
    if game["kind"] == "ball":
        ball = game.get("ball", {})
        out.update(ball={"x": round(ball.get("x", GAME_WIDTH / 2), 1), "y": round(ball.get("y", .55), 2)},
                   teams={s: t for s, t in game.get("teams", {}).items() if s in game["joined"]},
                   team_scores=game.get("team_score", {"blue": 0, "orange": 0}), goal_until=game.get("goal_until", 0))
    if game["kind"] == "petrace":
        out.update(pos={s: round(v, 3) for s, v in game.get("pos", {}).items()})
    if game["kind"] == "fashion":
        out.update(theme=game.get("theme"), walker=game.get("walker"), walk_no=game.get("walk_no", 0),
                   walked=game.get("walked", []), reactions=game.get("reactions", {}),
                   awards=game.get("awards", {}), dress_ready=game.get("ready", []),
                   dress=game["phase"] == "dressing")
    if game["kind"] == "prop":
        out.update(prop_view(game, you))
    return out


# What a screen needs each time to keep the pals it already has in step. The drawings, names and
# clothes are sent once, in `members`, so the frequent updates stay small on school wifi.
SYNC_KEYS = ("seat", "x", "y", "tx", "ty", "concealed", "tucked", "playing", "role", "prop", "hid", "team")


def sync_row(spot, you):
    row = game_room_row(spot, you)
    return {k: row[k] for k in SYNC_KEYS if k in row}


def game_room_row(spot, you):
    row, game = room_row(spot), pixel_room.get("game")
    active = game and (game["phase"] in ("hiding", "drawing", "playing")
                       or (game["kind"] == "fashion" and game["phase"] in ("dressing", "runway")))
    if not active or spot["seat"] not in game["joined"]:
        return row
    seat = spot["seat"]
    hidden = game["kind"] == "hide" and seat != you and seat != game["it"] and seat not in game["found"] and (game["phase"] == "hiding" or seat in game["hidden"])
    # A Prop Hunt hider's pal is nowhere: only its prop is out, and nobody is told which.
    hidden = hidden or (game["kind"] == "prop" and seat != you and seat != game["it"] and seat not in game["found"])
    motion = game["motion"][seat]
    row.update(tx=motion["tx"], ty=motion["ty"], concealed=hidden, playing=True, prop=False,
               tucked=(seat in game["hidden"] or seat in game.get("frozen", {})) and seat not in game["found"],
               role=("SEEKER" if game["kind"] == "hide" else "IT") if seat == game["it"] else "FOUND" if seat in game["found"] else "")
    if game["kind"] == "ball":
        row["team"] = game.get("teams", {}).get(seat)
    if hidden:
        row.update(x=160, y=.55, tx=160, ty=.55, tucked=False)
    return row


def room_keep_up():
    room, now = pixel_room, time.time()
    for pid in [k for k, s in room["here"].items() if now - s["seen"] > ROOM_AWAY]:
        gone = room["here"].pop(pid)
        wedding_leave(gone["seat"])
        openhouse_host_gone(gone["seat"])
        room_event("leave", loc=gone["loc"], seat=gone["seat"])
    game_tick(now)
    wedding_tick(now)
    photo_tick(now)
    birthday_tick(now)
    birthday_crowns_today()
    openhouse_keep_up(now)
    if room["shower"] and now > room["shower"]["ends"]:
        room["shower"] = None
        room["next_shower"] = now + random.uniform(*SHOWER_GAP)
        room_event("shower_end", loc=0)
    # 🌠 Star showers don't come by themselves any more (ej, Dec 4: stars shouldn't just rain down and hand
    # out things). The teacher starts one with 🌠 Star shower now, and catching is for fun: no coins.


def room_set(on):
    pixel_room.update(room_empty(), open=bool(on), words=pixel_room["words"])
    with room_news:
        room_news.notify_all()


# What the class screen says each child is up to, by their last tap.
DOING = {"wave": "👋 Waving", "dance": "💃 Dancing", "jump": "🦘 Jumping", "cheer": "🎉 Cheering", "spin": "🌀 Spinning", "nap": "😴 Napping",
         "say": "💬 Talking", "fx": "✨ Making a party", "toy": "🎈 Playing", "fish": "🎣 Fishing", "mymove": "🌟 Doing their My Move",
         "perform": "🎤 Doing their show",
         "buy": "🛍️ Shopping", "wish": "🛍️ Shopping", "dig": "⛏️ Digging for treasure", "secret": "🗝️ At a secret door", "goal": "🎯 Home goals", "furnish": "🛋️ Decorating", "unfurnish": "🛋️ Decorating", "style": "🛋️ Decorating", "look": "🎨 Painting the walls",
         "place": "🖼️ Showing a drawing", "find": "💎 Found a gem!", "five": "🙌 High-fiving", "bolt": "🤖 With Bolt", "shake": "🤝 Making a handshake", "cave": "🪨 At the cave", "bell": "🔔 Coding a doorbell", "walk": "🚶 Exploring", "go": "🚶 Exploring",
         "catch": "🌠 Catching stars", "home": "🚪 Moving house to house", "chest": "🧰 Coding a chest open",
         "wedding": "💒 At a wedding", "wedding_pick": "💒 At a wedding", "birthday": "🎂 At a birthday party"}
DOING_FOR = 20             # seconds a tap still counts as what they're doing

# 🎯 Today's jobs: three small things to do in the Hang out, the same for the whole class each day,
# so friends can help each other. key: (icon, words, how many). Each one pays a few play coins, and
# all three open a gift box (or pay coins once every box gift is theirs) and fill the party meter a bit.
# key: (icon, words, how many, how to do it). The apple and ball jobs happen in a game, so
# they need 2 or more players before they can be done, like the finish a game job.
DAY_JOBS = {"five": ("🙌", "High-five 2 friends", 2, "Click a friend's pal."),
            "catch": ("🌠", "Catch 3 falling stars", 3, "Stars fall in a star shower. Run under them!"),
            "gem": ("💎", "Find a gem", 1, "Walk near a sparkly 💎 in the world."),
            "fish": ("🎣", "Catch something at the pier", 1, "Click the blue ring at the Beach."),
            "game": ("🎮", "Finish a game with friends", 1, "Start or join one below."),
            "fashion": ("👗", "Walk the runway in Fashion show", 1, "Start or join 👗 Fashion show with a friend. Then tap Ready!"),
            "apples": ("🍎", "Grab 5 apples in Apple grab", 5, "Start or join 🍎 Apple grab with a friend. Walk onto apples to grab them."),
            "ball": ("⚽", "Score a goal in Pal ball", 1, "Start or join ⚽ Pal ball with a friend. Kick the ball into your team's goal."),
            "code": ("💻", "Solve a Code race job", 1, "Start a 💻 Code race below with a friend."),
            "clap": ("👏", "Clap for a friend's move", 1, "When a friend does their ✨ My Move, press 👏 Clap."),
            "visit": ("🚪", "Visit a friend's home", 1, "Open 🏠 Home and pick a friend."),
            "star": ("⭐", "Earn a star in a coding mission", 1, ""),
            "party": ("🪩", "Dance at the same time as 2 friends", 1, "Ask 2 friends to press 💃 Dance with you."),
            "chest": ("🧰", "Code a chest open", 1, "Walk to a 🧰 chest in the world and code it open."),
            "mural": ("🖼️", "Paint 10 class mural squares", 10, "Open 🖼️ Art, then tap 🖼️ Class mural. Tap a square to paint it."),
            "pat": ("🐾", "Pat 2 friends' pets", 2, "Click a friend's pet. No pet yet? Hatch one in 🐾 Pets!"),
            "hoop": ("⭕", "Jump your pet through the hoop", 1, "Go to 🐾 Pet Park and click the hoop. No pet yet? Hatch one in 🐾 Pets!")}
CODING_JOBS = ("star", "code", "chest")      # every day has one of these, so the Hang out leads back to coding
DAY_JOBS_EACH = 3
DAY_JOB_COINS = 5
DAY_JOBS_ALL_COINS = 15


def day_order():
    """Today's order of every job, the same on every screen."""
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    return today, random.Random("jobs " + today).sample(sorted(DAY_JOBS), len(DAY_JOBS))


def day_pick(order, can=lambda key: True):
    """The first jobs in today's order that can be done, with at least one coding job among them."""
    keys = [k for k in order if can(k) and k != "catch"][:DAY_JOBS_EACH]      # 🌠 showers only come when the teacher starts one
    if not any(k in CODING_JOBS for k in keys):
        keys[-1] = next(k for k in order if k in CODING_JOBS and can(k))
    return keys


def day_jobs(entry):
    """This student's jobs today: the class's jobs for the day, swapping out a gem when there's none
    left to find, or a mission star when they have them all."""
    today, order = day_order()
    jobs = entry.get("day_jobs")
    if not jobs or jobs.get("day") != today:
        gems = any(k[:-1] in hang_places() and k not in entry["found"] for k in pixel.HANG_FINDS)
        stars = pixel_stars(entry) < 3 * len(pixel.LEVELS)
        park = "petpark" in hang_places()
        keys = day_pick(order, lambda k: (k != "gem" or gems) and (k != "star" or stars) and (k != "hoop" or park))
        jobs = entry["day_jobs"] = {"day": today, "keys": keys, "have": {}, "with": [], "paid": False}
    return jobs


def day_job(p, key, who=None):
    """Something that counts for one of today's jobs. `who` makes a job count different friends."""
    if not p:
        return
    entry = pixel_entry(p)
    jobs = day_jobs(entry)
    need = DAY_JOBS[key][2]
    if key not in jobs["keys"] or jobs["have"].get(key, 0) >= need or (who and who in jobs["with"]):
        return
    if who:
        jobs["with"].append(who)
    jobs["have"][key] = jobs["have"].get(key, 0) + 1
    if jobs["have"][key] == need:
        pixel_pay(p, DAY_JOB_COINS)
        if not jobs["paid"] and all(jobs["have"].get(k, 0) >= DAY_JOBS[k][2] for k in jobs["keys"]):
            jobs["paid"] = True
            left = [g for g in pixel.BOX_GIFTS if g not in pixel_owned(entry)]
            if left:
                jobs["gift"] = random.choice(left)
                entry["gifts"].append(jobs["gift"])
            else:
                jobs["coins"] = pixel_pay(p, DAY_JOBS_ALL_COINS, play=False)
            hang_fill(2)
            pixel_feed_add(f"🎯 {hang_name(p)} did all of today's jobs!")
    pixel_save_soon()


def day_jobs_view(entry):
    jobs = day_jobs(entry)
    return {"list": [{"key": k, "icon": DAY_JOBS[k][0], "words": DAY_JOBS[k][1], "have": jobs["have"].get(k, 0), "need": DAY_JOBS[k][2],
                      "how": DAY_JOBS[k][3]}
                     for k in jobs["keys"]],
            "done": jobs["paid"], "gift": jobs.get("gift"), "coins": jobs.get("coins", 0)}


def room_person(spot):
    """Where a child is and what they're doing, for the people list."""
    owner = home_owner(spot["loc"]) if spot["loc"] else None
    if owner:
        where = "🏠 Their home" if pixel_room["here"].get(owner["id"]) is spot else f"🏠 {hang_name(owner)}'s home"
    else:
        places = hang_places()
        where = places[max(0, min(len(places) - 1, int(spot["x"] // pixel.PLACE_W)))]
    game, did = pixel_room.get("game"), spot.get("did")
    if game and spot["seat"] in game.get("joined", []):
        doing = ("🎨 Drawing" if game.get("drawer") == spot["seat"] else "🤔 Guessing") if game["kind"] == "draw" \
            else ("👗 On the runway" if game.get("walker") == spot["seat"] else "👗 Getting ready" if game["phase"] == "dressing" else "👗 Cheering") if game["kind"] == "fashion" \
            else "🎮 In a game" if game["kind"] != "code" else "⭐ Solved it" if spot["seat"] in game.get("solved", []) else "💻 Coding"
    elif spot.get("bite"):
        doing = "🎣 Fishing"
    elif did and time.time() - did[1] < DOING_FOR:
        doing = did[0]
    elif spot["rest"]:
        doing = "🎢 On a ride" if spot["rest"].startswith("ride:") else {"sit": "🪑 Sitting", "read": "📖 Reading"}.get(spot["rest"], "")
    else:
        doing = ""
    return {"seat": spot["seat"], "name": spot["name"], "loc": spot["loc"], "home": hang_name(owner) if owner else "", "where": where, "doing": doing}


def room_view(p, after, watch=0):
    room = pixel_room
    room_keep_up()
    spot = room["here"].get(p["id"]) if p else None
    if spot:
        spot["seen"] = time.time()
    first = room["events"][0]["n"] if room["events"] else room["seq"] + 1
    whole = after < 0 or after + 1 < first or after > room["seq"] or bool(spot and spot.pop("fresh", False))
    # Each screen is sent only the place its pal is in: the world outside, or one home.
    watched = home_owner(watch) if watch else None
    loc = spot["loc"] if spot else home_of(pixel_entry(watched))["id"] if watched else 0     # the class screen can look into a home
    here = [s for s in room["here"].values() if s["loc"] == loc]
    owner = home_owner(loc) if loc else None
    owned = home_of(pixel_entry(owner)) if owner else {}
    rooms = home_rooms(owned) if owner else []
    slots = {room_slot(r) for r in rooms}
    isle_owner = island_owner(loc) if loc and not owner else None       # 🏝️
    places = (["home" if n in slots else "" for n in range(pixel.HOUSE_SLOTS)] if owner
              else ["isle"] * island_of(pixel_entry(isle_owner))["size"] if isle_owner else hang_places())
    out = {"open": room["open"], "words": room["words"], "seq": room["seq"], "you": spot["seat"] if spot else None,
           "meter": hang_view(), "places": places, "game": game_view(spot["seat"] if spot else None),
           "island": island_view(isle_owner, p) if isle_owner else None,
           "wedding": wedding_view() if not loc else None, "birthday": birthday_view(),
           "photo": photo_view(spot) if not loc else None,
           "cover": [] if loc else GAME_COVER, "home": home_view(owner, p) if owner else None, "world": hang_places(),
           "people": [room_person(s) for s in room["here"].values()], "loc": loc,
           "class_jobs": [DAY_JOBS[k][:2] for k in day_pick(day_order()[1], lambda k: k != "hoop" or "petpark" in hang_places())]}
    out["tinkers"] = [] if loc else tinkers_view()
    out["cave"] = None if loc else cave_view(p)
    out["park"] = None if loc else park_view(p)
    out["swarm"] = None if loc else swarm_view()
    house = openhouse_at(loc) if loc else None
    out["openhouse"] = openhouse_public(house, spot["seat"] if spot else None) if house else None
    out["house_invite"] = openhouse_invite(spot)
    if winter() and not loc:
        out["snowman"] = snowman_view()
    if not p:          # the class screen: how many have done all of today's jobs, and opened each chest
        out["pets"] = class_pets_view()
        counts = chest_counts()
        out["chests"] = [{"place": place, "x": x, "deep": deep, "open": False, "count": counts[place],
                          "job": pixel.chest_job(place, day_order()[0])["job"]} for place, (x, deep) in pixel.CHEST_SPOTS.items()]
        today = day_order()[0]
        out["jobs_done"] = sum(1 for q in players.values() if q.get("pixel") and (q["pixel"].get("day_jobs") or {}).get("day") == today
                               and q["pixel"]["day_jobs"].get("paid"))
    if p:
        entry = pixel_entry(p)
        pixel_prizes(p)
        out.update(coins=entry["coins"], play_left=pixel_play_cap(entry) - pixel_play_today(entry),
                   owned=pixel_owned(entry), progress=pixel_progress(entry), jobs=day_jobs_view(entry),
                   stuff=entry["stuff"], news=int(entry.get("news", 0) >= pixel.NEWS), shop_nudge=pixel_shop_nudge(entry),
                   lv=pixel_level_view(entry), power=power_view(p), bolt=bolt_view(entry), bell=bool(entry["bell"]))
        if entry["paint_news"]:
            out["paint_news"] = entry["paint_news"]
        if entry["market_news"]:
            out["market_news"] = entry["market_news"]
        out["sales"] = entry.get("sales", [])[-8:]           # 📒 the newest lines of their sales book
        out["sales_n"], out["sales_coins"] = len(entry.get("sales", [])), sum(s["coins"] for s in entry.get("sales", []))
    if whole:
        out.update(members=[game_room_row(s, out["you"]) for s in here], events=[],
                   placed=[room_placed_row(r, p, room_left(owned, n)) for n, each in enumerate(rooms) for r in each["art"]]
                   if owner else [] if loc else [room_placed_row(r, p) for r in pixel_class.get("placed", [])],
                   shower=room["shower"]["stars"] if room["shower"] and not loc else None,
                   tree=tree_rows() if winter() and not loc else [])
        out["mural"] = mural_view(p)
        if not loc and museum_open():
            out["museum"] = museum_wall()
        if not loc:
            out["market"] = market_world()
            out["my_stall"] = stall_of(p) if p else None
        if p and winter():
            out["ornament"] = next((r["key"] for r in pixel_class.get("tree", []) if r["owner"] == p["id"]), None)
    else:
        # Each screen sees its own place, except the class projector: it also gets
        # the class-wide moments, so Auto never misses one from another place.
        out["events"] = [e for e in room["events"] if e["n"] > after and
                         (e["loc"] in (None, loc) or (not p and room_moment(e)))]
    # Snapshots restore newly revealed pals and keep concealed positions off every
    # other child's browser (including the class projector). No stale trails leak.
    if room.get("game"):
        out["game_members"] = [sync_row(s, out["you"]) for s in here]
        active = (set(room["game"]["joined"])
                  if room["game"]["phase"] in ("hiding", "playing") and room["game"]["kind"] not in STILL_GAMES
                  else set())     # nothing is hidden in a Code race, and a finished round hides nothing
        # At the fashion show, clothes and reactions happen to players who are still in
        # the round, so those events must reach every screen too.
        keep = ("leave", "move") + (("wear", "react", "say", "clap", "feel", "fx") if room["game"]["kind"] == "fashion" else ())
        out["events"] = [e for e in out["events"] if e.get("seat") not in active and e.get("other") not in active or e["kind"] in keep]
    elif not whole:
        out["game_members"] = [sync_row(s, out["you"]) for s in here]
    return out


def pixel_play_day(entry):
    """Today's [date, play coins so far, missions finished] for a student, started fresh each day."""
    day, today = entry.setdefault("play_day", ["", 0]), time.strftime("%Y-%m-%d", time.localtime(time.time()))
    if day[0] != today:
        day[:] = [today, 0, 0]
    while len(day) < 3:
        day.append(0)
    return day


def pixel_play_cap(entry):
    """🎮 How many play coins the Hang out pays today: more for each mission finished today."""
    day = entry.get("play_day") or ["", 0]
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    return pixel.PLAY_COINS_DAY + pixel.PLAY_PER_MISSION * (day[2] if day[0] == today and len(day) > 2 else 0)


def pixel_play_today(entry):
    day = entry.get("play_day") or ["", 0]
    return day[1] if day[0] == time.strftime("%Y-%m-%d", time.localtime(time.time())) else 0


def room_width(spot):
    """How wide the place this pal is in is: a home is one screen for each room."""
    owner = home_owner(spot["loc"]) if spot["loc"] else None
    isle_owner = island_owner(spot["loc"]) if spot["loc"] and not owner else None
    if isle_owner:
        return pixel.PLACE_W * island_of(pixel_entry(isle_owner))["size"]
    return pixel.PLACE_W * pixel.HOUSE_SLOTS if owner else pixel.PLACE_W if spot["loc"] else hang_width()


# ---- Homes: a room of your own, which friends can visit ---------------------------------
def home_view(owner, p):
    """A whole home: its rooms side by side, and everything in them with its x along the row."""
    entry = pixel_entry(owner)
    home = home_of(entry)
    rooms, points = home_rooms(home), home_points(entry)
    shut = secret_shut(home, owner, pixel_room["here"].get(p["id"]) if p else None)     # 🗝️ for this visitor
    level = max(home["level"], pixel.home_level(points))     # a level, once reached, is kept
    after = pixel.HOME_LEVELS[level + 1] if level + 1 < len(pixel.HOME_LEVELS) else None
    out = {"name": hang_name(owner), "mine": owner is p,
           "rooms": [dict({"kind": room_kind(r), "name": room_name(r), "icon": room_icon(r), "wall": r["wall"], "floor": r["floor"], "at": r["at"]},
                          **({"locked": True} if r in shut else {}), **({"password": r["password"]} if owner is p and r.get("password") else {}))
                     for r in rooms],
           "items": [dict(i, x=i["x"] + room_left(home, n), **({"coded": True} if made_code(entry, i["key"]) else {}))
                     for n, r in enumerate(rooms) for i in r["items"]],
           "house": [pixel.HOUSE_W, pixel.HOUSE_H, pixel.HOUSE_DEEP if home_plan_rules(rooms)["dug"] else 0],
           "more": len(home["rooms"]) < len(pixel.HOME_ROOMS), "points": points, "level": level, "next": after and after[1],
           "things": home_things(home),
           "hearts": len(home["hearts"]), "hearted": bool(p) and p["id"] in home["hearts"],
           "pets": home_pets(owner, entry, len(rooms))}
    if owner is p:
        out["house_cool"] = 0 if no_wait(p) else max(0, math.ceil(entry.get("openhouse_cool", 0) - time.time()))
        out["goals"] = home_goals_view(entry)
        out["digs_left"] = pixel.DIG_DAY - dig_today(entry)[1]
    return out


def home_pets(owner, entry, rooms):
    """🐾 The pets at home, each in a room. The one out with its owner in the Hang out is with them."""
    out = entry["pet_out"] if owner["id"] in pixel_room["here"] else -1
    pets = [pet for i, pet in enumerate(entry["pets"]) if i != out][:pixel.HOME_PETS]
    return [dict(pet_public(pet), room=i % max(1, rooms)) for i, pet in enumerate(pets)]


def room_icon(room):
    """The room's own emoji, for its door signs and the mini map."""
    return pixel.TREETOP["icon"] if room.get("key") == "r_treetop" else pixel.HOME_ROOMS[room["key"]]["icon"] if "key" in room else "🛋️"


def room_name(room):
    return pixel.TREETOP["name"] if room.get("key") == "r_treetop" else pixel.HOME_ROOMS[room["key"]]["name"] if "key" in room else pixel.HOME_FIRST


def room_heart(p, spot):
    """A visitor gives the home they're in a heart: once each, and the owner gets coins."""
    owner = home_owner(spot["loc"]) if spot["loc"] else None
    if not owner or owner is p:
        return {"error": "Give a heart to a friend's home when you visit it."}
    home = home_of(pixel_entry(owner))
    if p["id"] in home["hearts"]:
        return {"error": "You gave this home a heart already."}
    home["hearts"].append(p["id"])
    pixel_pay(owner, pixel.COINS_HEART, play=False)
    room_event("fx", loc=spot["loc"], seat=spot["seat"], name="hearts", x=spot["x"])
    room_event("home", loc=home["id"])
    home_grow(owner)
    pixel_save_soon()
    return {"ok": True}


# ---- 🏝️ My island (pixel_island.py) ------------------------------------------------------
def island_of(entry):
    """A student's island, made the first time it's needed: a sandbar with their house on it."""
    isle = entry.setdefault("island", {})
    if "id" not in isle:            # numbered with the homes, so a place number is never both
        pixel_class["homes"] = pixel_class.get("homes", 0) + 1
        isle["id"] = pixel_class["homes"]
    for key, value in (("size", 1), ("parts", []), ("shells", 0), ("creatures", {}), ("hearts", []), ("show", []), ("level", 0),
                       ("stored", {}), ("look", {}), ("goals", []), ("bottles", 0)):
        isle.setdefault(key, value)
    isle.setdefault("paint", {})
    for part, colours in pixel_island.HOUSE_PAINTS.items():
        isle["paint"].setdefault(part, next(iter(colours)))
    return isle


def island_look(isle):
    """🎨 The island's sky, sea, sand and grass: the key picked for each, or the first."""
    return {part: isle["look"].get(part) if isle["look"].get(part) in looks else next(iter(looks))
            for part, looks in pixel_island.LOOKS.items()}


def island_owner(number):
    return next((q for q in players.values() if (q.get("pixel") or {}).get("island", {}).get("id") == number), None)


def island_points(isle):
    found = isle["creatures"].values()
    return (5 * isle["size"] + 2 * (len(isle["parts"]) + sum(isle["stored"].values())) + len(isle["creatures"])
            + 2 * sum(1 for c in found if c[1]) + len(isle["hearts"]))


def island_habitats(isle):
    return [pixel_island.PARTS[part["key"]]["habitat"] for part in isle["parts"] if pixel_island.PARTS[part["key"]].get("habitat")]


def island_grow(p):
    """A new island level pays coins and goes in the class feed. Returns its name, or None."""
    entry = pixel_entry(p)
    isle = island_of(entry)
    level = pixel_island.level_of(island_points(isle))
    if level <= isle["level"]:
        return None
    gained, isle["level"] = level - isle["level"], level
    pixel_pay(p, pixel_island.LEVEL_COINS * gained, play=False)
    name = pixel_island.LEVELS[level][1]
    pixel_feed_add(f"🏝️ {hang_name(p)}'s island is now a {name}!")
    return name


def island_goal_counts(isle):
    """How far an island has got with each thing the 🎯 Island goals count (pixel_island.GOALS)."""
    keys = [x["key"] for x in isle["parts"]] + list(isle["stored"])
    return {"built": len(isle["parts"]), "size": isle["size"], "named": int(bool(isle.get("title"))),
            "looks": int(any(isle["look"].values())), "painted": int(any(x.get("paint") for x in isle["parts"])),
            "kinds": len(isle["creatures"]), "golds": sum(1 for c in isle["creatures"].values() if c[1]),
            "homes": len({k for k in keys if pixel_island.PARTS[k].get("habitat")}), "bottles": isle["bottles"],
            "hearts": len(isle["hearts"]), "level": isle["level"],
            "legends": len({k for k in keys if pixel_island.PARTS[k].get("legend")})}


ISLE_GOAL_ALL = {"size": pixel_island.MAX_SIZE, "kinds": len(pixel_island.CREATURES), "homes": len(pixel_island.HABITATS)}


def island_goals_view(isle):
    """🎯 Each island goal, how far along it is, and whether its coins are collected."""
    counts, out = island_goal_counts(isle), []
    for key, icon, words, what, need, coins in pixel_island.GOALS:
        need = need or ISLE_GOAL_ALL[what]
        out.append({"key": key, "icon": icon, "words": words, "have": min(counts[what], need), "need": need, "coins": coins,
                    "done": counts[what] >= need, "got": key in isle["goals"]})
    return out


def island_badges(p, earned):
    entry = pixel_entry(p)
    isle = island_of(entry)
    have = isle["creatures"]
    if have:
        pixel_badge(p, "isle_friend", earned)
    if any(c[1] for c in have.values()):
        pixel_badge(p, "isle_gold", earned)
    pages = {h: [k for k, c in pixel_island.CREATURES.items() if c[2] == h] for h in pixel_island.HABITATS}
    if any(all(k in have for k in kinds) for kinds in pages.values()):
        pixel_badge(p, "isle_page", earned)
    if all(k in have for k in pixel_island.CREATURES):
        pixel_badge(p, "isle_book", earned)
    if isle["size"] >= pixel_island.MAX_SIZE:
        pixel_badge(p, "isle_big", earned)
    if len(isle["hearts"]) >= 10:
        pixel_badge(p, "isle_loved", earned)


def island_view(owner, p):
    """An island as its screens draw it, and, for its owner, what to build next."""
    entry = pixel_entry(owner)
    isle = island_of(entry)
    spots = pixel_island.spots(isle["size"])
    shown = []
    for part in isle["parts"]:
        habitat = pixel_island.PARTS[part["key"]].get("habitat")
        if not habitat:
            continue
        here = sorted(((k, c) for k, c in isle["creatures"].items() if pixel_island.CREATURES[k][2] == habitat),
                      key=lambda kc: (not kc[1][1], pixel_island.CREATURES[kc[0]][3]))     # golden first, then the rarest
        shown += [{"key": k, "emoji": pixel_island.CREATURES[k][0], "gold": bool(c[1]), "x": spots[part["at"]][0], "habitat": habitat}
                  for k, c in here[:pixel_island.HABITAT_SHOWN]]
    points, level = island_points(isle), isle["level"]
    after = pixel_island.LEVELS[level + 1] if level + 1 < len(pixel_island.LEVELS) else None
    out = {"name": hang_name(owner), "mine": owner is p, "id": isle["id"], "size": isle["size"],
           "parts": [{"key": part["key"], "x": spots[part["at"]][0], "at": part["at"], "paint": part.get("paint", 0), "flip": bool(part.get("flip"))}
                     for part in isle["parts"]],
           "look": island_look(isle),
           "spots": spots, "shells": isle["shells"], "creatures": shown,
           "show": [dict(zip(("icon", "name"), PIXEL_BADGES[k][:2]), key=k) for k in isle["show"] if k in PIXEL_BADGES],
           "level": level, "level_name": pixel_island.LEVELS[level][1], "points": points, "next": after and after[0],
           "hearts": len(isle["hearts"]), "hearted": bool(p) and p["id"] in isle["hearts"],
           "house": island_house(entry, isle), "title": isle.get("title", "")}
    if owner is p:
        out["bottle"] = isle.get("bottle_day") != pixel_day_name()
        out["book"] = {k: c for k, c in isle["creatures"].items()}
        out["grow"] = pixel_island.SIZES.get(isle["size"] + 1)
        out["stored"] = {k: n for k, n in isle["stored"].items() if n}
        out["goals"] = island_goals_view(isle)
    return out


def island_house(entry, isle):
    """🏠 How the house on an island looks: bigger as the home inside gets more rooms, in its paint."""
    home = home_of(entry)
    rooms = len(home_rooms(home)) - ("top" in home)
    return {"tier": pixel_island.house_tier(rooms), "rooms": rooms, "wall": isle["paint"]["wall"], "roof": isle["paint"]["roof"], "door": isle["paint"]["door"],
            "home": pixel.HOME_LEVELS[home["level"]][0], "tree": "top" in home}


def island_door(p, spot, data):
    """🏝️ Out the front door of a house onto its island ("island"), or from an island in at
    its house's door ("house"). Not in a house or on an island, "island" goes to your own."""
    if data.get("house"):
        owner = island_owner(spot["loc"]) if spot["loc"] else None
        if not owner:
            return {"error": "There's no house here."}
        home = home_of(pixel_entry(owner))
        room_go(spot, home["id"], room_left(home, 0) + 70, .5)       # just inside the front door
        return {"ok": True}
    owner = home_owner(spot["loc"]) if spot["loc"] else None
    if data.get("seat") is not None:
        owner = next((players.get(pid) for pid, s in pixel_room["here"].items() if s["seat"] == data["seat"]), None)
        if not owner:
            return {"error": "That friend isn't here right now."}
    owner = owner or p
    isle = island_of(pixel_entry(owner))
    room_go(spot, isle["id"], pixel_island.HOUSE_X + 10 + spot["seat"] * 23 % 40, .45)
    if owner is not p and not data.get("from_house"):
        day_job(p, "visit")
    pixel_save_soon()
    return {"ok": True}


def island_do(p, spot, data):
    """🏝️ Everything a student does to their island: "do" is buy, grow, move, edit, store, paint,
    look, name, goal, bottle, shell, show or heart."""
    entry = pixel_entry(p)
    isle, do = island_of(entry), data.get("do")
    earned = []
    if do == "heart":
        owner = island_owner(spot["loc"]) if spot["loc"] else None
        if not owner or owner is p:
            return {"error": "Give a heart to a friend's island when you visit it."}
        theirs = island_of(pixel_entry(owner))
        if p["id"] in theirs["hearts"]:
            return {"error": "You gave this island a heart already."}
        theirs["hearts"].append(p["id"])
        pixel_pay(owner, pixel_island.COINS_HEART, play=False)
        room_event("fx", loc=spot["loc"], seat=spot["seat"], name="hearts", x=spot["x"])
        island_badges(owner, None)
        island_grow(owner)
        room_event("island", loc=theirs["id"])
        pixel_save_soon()
        return {"ok": True}
    if do == "show":           # 🏆 the badges on the trophy pier
        keys = data.get("keys")
        if not isinstance(keys, list) or not all(isinstance(k, str) and k in entry["badges"] for k in keys):
            return {"error": "bad"}
        isle["show"] = list(dict.fromkeys(keys))[:pixel_island.SHOW_MAX]
    elif do == "buy":
        key = data.get("key")
        part = pixel_island.PARTS.get(key) if isinstance(key, str) else None
        if not part:
            return {"error": "bad"}
        stored = isle["stored"].get(key, 0)       # 📦 one that was put away goes back out free
        if not stored and pixel_island.one_only(key) and any(x["key"] == key for x in isle["parts"]):
            return {"error": f"Your island has a {part['name'].lower()} already!"}
        if part.get("needs") and not any(x["key"] == part["needs"] for x in isle["parts"]):
            need = pixel_island.PARTS[part["needs"]]
            return {"error": f"The {part['name'].lower()} needs a {need['icon']} {need['name'].lower()} first!"}
        if not stored and isle["level"] < part.get("level", 0):
            return {"error": f"The {part['name'].lower()} opens when your island is a {pixel_island.LEVELS[part['level']][1]}!"}
        taken = {x["at"] for x in isle["parts"]}
        free = next((n for n, (_, kind) in enumerate(pixel_island.spots(isle["size"])) if kind == part["spot"] and n not in taken), None)
        if free is None:
            return {"error": f"There's no {part['spot']} spot left. 🗺️ Grow your island to make more room!"}
        if stored:
            isle["stored"][key] = stored - 1
            isle["parts"].append({"key": key, "at": free})
            return island_done(p, isle, earned)
        if entry["coins"] < part["price"]:
            return {"error": f"You need {part['price'] - entry['coins']} more coins. A coding mission pays the most!"}
        entry["coins"] -= part["price"]
        isle["parts"].append({"key": key, "at": free})
        if part.get("legend"):
            legend_feed(p, part["name"])
        elif part["price"] >= 150:
            pixel_feed_add(f"🏝️ {hang_name(p)} put a {part['name'].lower()} on their island!")
    elif do == "bottle":       # 🍾 the day's message in a bottle
        if spot["loc"] != isle["id"]:
            return {"error": "Go to your island to open the bottle."}
        if isle.get("bottle_day") == pixel_day_name():
            return {"error": "🍾 You opened today's bottle. Come back tomorrow for another!"}
        isle["bottle_day"] = pixel_day_name()
        isle["bottles"] += 1
        pixel_pay(p, pixel_island.BOTTLE_COINS, play=False)
        room_event("island", loc=isle["id"])
        pixel_save_soon()
        return {"ok": True, "note": random.choice(pixel_island.BOTTLE_NOTES), "coins": entry["coins"], "badges": earned}
    elif do == "name":         # ✏️ the island's own name ("" goes back to "My island")
        name = pixel.made_name(data.get("name"))
        if name and not pixel.made_name_ok(name):
            return {"error": "Please pick a different name. Friends will see it!"}
        isle["title"] = name
    elif do == "paint":        # 🎨 the house's walls, roof or door, free
        part, colour = data.get("part"), data.get("colour")
        colours = pixel_island.HOUSE_PAINTS.get(part) if isinstance(part, str) else None
        if not colours or not isinstance(colour, str) or colour not in colours:
            return {"error": "bad"}
        isle["paint"][part] = colour
    elif do == "look":         # 🎨 the island's sky, sea, sand or grass, free once its level is reached
        part, key = data.get("part"), data.get("key")
        if not isinstance(part, str) or not isinstance(key, str) or key not in pixel_island.LOOKS.get(part, {}):
            return {"error": "bad"}
        if not pixel_island.look_open(part, key, isle["level"]):
            look = pixel_island.LOOKS[part][key]
            return {"error": f"{look['name']} opens when your island is a {pixel_island.LEVELS[look['level']][1]}!"}
        isle["look"][part] = key if key != next(iter(pixel_island.LOOKS[part])) else None
    elif do == "goal":         # 🎯 a finished island goal's coins, once
        goal = next((g for g in island_goals_view(isle) if g["key"] == data.get("key")), None)
        if not goal:
            return {"error": "bad"}
        if goal["got"]:
            return {"error": "You got this one already! 🎉"}
        if not goal["done"]:
            return {"error": f"Not yet! {goal['words']}: {goal['have']} of {goal['need']}."}
        isle["goals"].append(goal["key"])
        pixel_pay(p, goal["coins"], play=False)
    elif do == "grow":
        price = pixel_island.SIZES.get(isle["size"] + 1)
        if price is None:
            return {"error": "Your island is as big as it gets! 🎉"}
        if entry["coins"] < price:
            return {"error": f"You need {price - entry['coins']} more coins. A coding mission pays the most!"}
        entry["coins"] -= price
        isle["size"] += 1
        pixel_feed_add(f"🗺️ {hang_name(p)}'s island grew bigger!")
    elif do in ("edit", "store"):      # 🖌️ a piece painted or flipped, or 📦 put away to put out again later
        part = next((x for x in isle["parts"] if x["at"] == data.get("from")), None) if type(data.get("from")) is int else None
        if not part:
            return {"error": "bad"}
        if do == "store":
            isle["parts"].remove(part)
            isle["stored"][part["key"]] = isle["stored"].get(part["key"], 0) + 1
        else:
            paint, flip = data.get("paint", part.get("paint", 0)), data.get("flip", bool(part.get("flip")))
            if type(paint) is not int or paint not in range(pixel_island.PART_PAINTS) or type(flip) is not bool:
                return {"error": "bad"}
            part["paint"], part["flip"] = paint, flip
    elif do == "move":         # ✋ a piece to another spot of its kind; a piece there swaps with it
        key, at, came = data.get("key"), data.get("at"), data.get("from")
        spots = pixel_island.spots(isle["size"])
        part = next((x for x in isle["parts"] if x["at"] == came), None) if type(came) is int else next((x for x in isle["parts"] if x["key"] == key), None)
        if not part or type(at) is not int or not 0 <= at < len(spots):
            return {"error": "bad"}
        key = part["key"]
        if spots[at][1] != pixel_island.PARTS[key]["spot"]:
            return {"error": f"That spot is for {spots[at][1]} things. Pick a spot like the one it's on."}
        other = next((x for x in isle["parts"] if x["at"] == at), None)
        if other:
            other["at"] = part["at"]
        part["at"] = at
    elif do == "shell":        # 🐚 open a shell on the beach: a creature for one of your homes for them
        if spot["loc"] != isle["id"]:
            return {"error": "Go to your island to open your shells."}
        if isle["shells"] < 1:
            return {"error": "No shells yet! Each new coding mission you finish washes one up on your beach."}
        habitats, gift = island_habitats(isle), None
        away = [k for k, n in isle["stored"].items() if n and pixel_island.PARTS[k].get("habitat")]
        if not habitats and away:       # 📦 its home was put away: out it goes again first
            part = pixel_island.PARTS[away[0]]
            return {"error": f"Put your {part['icon']} {part['name'].lower()} back out first, so a creature has a home! It's in 🏝️ Island, under 📦 Put away."}
        if not habitats:        # 🎁 the first creature needs a home: a tide pool, free
            taken = {x["at"] for x in isle["parts"]}
            kind = pixel_island.PARTS[pixel_island.STARTER_HOME]["spot"]
            free = next((n for n, (_, k) in enumerate(pixel_island.spots(isle["size"])) if k == kind and n not in taken), None)
            if free is None:
                return {"error": "Build a 🪸 Tide pool, 🌼 Meadow or 🪺 Nest tree first. Then shells open into creatures that live there!"}
            isle["parts"].append({"key": pixel_island.STARTER_HOME, "at": free})
            habitats, gift = island_habitats(isle), pixel_island.STARTER_HOME
        key, gold = pixel_island.pick_creature(habitats, random.random(), random.random())
        isle["shells"] -= 1
        had = isle["creatures"].get(key)
        count, golds = had or [0, 0]
        isle["creatures"][key] = [count + 1, golds + (1 if gold else 0)]
        emoji, name = pixel_island.CREATURES[key][:2]
        if gold:
            pixel_feed_add(f"🌟 {hang_name(p)} found a GOLDEN {name.lower()} on their island!")
        room_event("fx", loc=spot["loc"], seat=spot["seat"], name="stars", x=spot["x"])
        island_badges(p, earned)
        grew = island_grow(p)
        room_event("island", loc=isle["id"])
        pixel_save_soon()
        return dict({"ok": True, "creature": {"key": key, "emoji": emoji, "name": name, "gold": gold, "new": not had,
                                              "habitat": pixel_island.HABITATS[pixel_island.CREATURES[key][2]]["name"]},
                     "coins": entry["coins"], "badges": earned}, **({"grew": grew} if grew else {}), **({"gift": gift} if gift else {}))
    else:
        return {"error": "bad"}
    return island_done(p, isle, earned)


def island_done(p, isle, earned):
    """After a change to an island: its badges and level, everyone there told, saved."""
    island_badges(p, earned)
    grew = island_grow(p)
    room_event("island", loc=isle["id"])
    pixel_save_soon()
    return dict({"ok": True, "coins": pixel_entry(p)["coins"], "badges": earned}, **({"grew": grew} if grew else {}))


def island_shell(p):
    """🐚 A first-time mission washes a shell up on the student's island (unless the teacher
    turned shells off). They wait there, up to SHELLS_MAX."""
    if pixel_class.get("shells_off"):
        return False
    isle = island_of(pixel_entry(p))
    if isle["shells"] >= pixel_island.SHELLS_MAX:
        return False
    isle["shells"] += 1
    room_event("island", loc=isle["id"])
    return True


def room_go(spot, loc, x, y):
    """Moves a pal between the world and a home. Each place is told, and the
    pal's own screen starts again in the new one."""
    if spot["loc"] == loc:
        return
    game = pixel_room.get("game")
    if game and game["phase"] == "lobby" and spot["seat"] in game["joined"]:
        game["joined"].remove(spot["seat"])
    train_drop(spot)
    room_event("leave", loc=spot["loc"], seat=spot["seat"])
    if not spot["loc"]:
        spot["outside"] = spot["x"]
    spot.update(loc=loc, x=x, y=y, rest=None, fresh=True)
    spot.pop("bite", None)
    room_event("join", loc=loc, member=room_row(spot))
    openhouse_host_moved(spot)


def room_home(p, spot, data):
    if data.get("out"):
        room_go(spot, 0, spot.get("outside", 160), .5)
        return {"ok": True}
    if data.get("island") or data.get("house"):
        return island_door(p, spot, data)
    host = p
    if data.get("seat") is not None:
        host = next((players.get(pid) for pid, s in pixel_room["here"].items() if s["seat"] == data["seat"]), None)
        if not host:
            return {"error": "That friend isn't here right now."}
    home = home_of(pixel_entry(host))
    room_go(spot, home["id"], room_left(home, 0) + 60 + spot["seat"] * 37 % 90, .5)       # just inside the front door
    bell = None
    if host is not p:
        day_job(p, "visit")
        bell = bell_rings(p, host, home)
    grew = home_grow(p) if host is p else None      # a home furnished before levels catches up here
    pixel_save_soon()
    return dict({"ok": True}, **({"grew": grew} if grew else {}), **({"bell": bell} if bell else {}))


def room_furnish(p, spot, data):
    """Changes this student's own home. They have to be standing in it. A new piece
    goes out by its key, while one that's out already moves (or goes away) by its number."""
    entry = pixel_entry(p)
    home = home_of(entry)
    if spot["loc"] != home["id"]:
        return {"error": "Go to your own home to change it."}
    rooms, what, piece = home_rooms(home), data.get("what"), data.get("piece")
    if what == "look":
        key, n = data.get("key"), data.get("room")
        if not isinstance(key, str) or not pixel_has(entry, key) or key in pixel.FURNITURE:
            return {"error": "bad"}
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < len(rooms):
            n = home_room_at(home, spot["x"]) or 0      # the room the pal is in
        rooms[n]["wall" if key in pixel.HOME_WALLS else "floor"] = key
    elif what == "unfurnish":
        for room in rooms:
            room["items"] = [i for i in room["items"] if i["id"] != piece]
    elif what == "style":       # paint it, flip it, make it bigger or smaller
        item = next((i for r in rooms for i in r["items"] if i["id"] == piece), None)
        paint, size, flip = data.get("paint", item and item.get("paint", 0)), data.get("size", item and item.get("size", 1)), data.get("flip", item and item.get("flip", False))
        if not item or type(paint) is not int or type(size) is not int or type(flip) is not bool or paint not in range(pixel.FURN_PAINTS) or size not in range(pixel.FURN_SIZES):
            return {"error": "bad"}
        for key, value, plain in (("paint", paint, 0), ("size", size, 1), ("flip", flip, False)):
            if value == plain:
                item.pop(key, None)
            else:
                item[key] = value
    else:
        x, y = room_number(data.get("x"), 16, pixel.PLACE_W * pixel.HOUSE_SLOTS - 16), room_number(data.get("y"), 0, 1)
        n = home_room_at(home, x) if x is not None else None
        if n is None or y is None:
            return {"error": "bad"}
        x = max(16, min(pixel.PLACE_W - 16, x - room_left(home, n)))      # a thing stays inside one room
        if n == 0:
            x = max(pixel.HOME_FRONT, x)                                # and clear of the way outside
        if piece is not None:
            item = next((i for r in rooms for i in r["items"] if i["id"] == piece), None)
            if not item:
                return {"error": "bad"}
        else:
            key, made = data.get("key"), made_item(entry, data.get("key"))
            painting = painting_find(entry, key)
            if painting:    # 🎨 a painting, hung on the wall: y is how high up the wall
                if any(i["key"] == key for r in rooms for i in r["items"]):
                    return {"error": f"“{painting['title']}” is on your wall already! Use ✋ Move my things to move it."}
                home["item_seq"] += 1
                item = {"id": home["item_seq"], "key": key, "name": painting["title"], "wall": True,
                        "pic": {"art": painting["art"], "frame": painting["frame"]}}
            elif made:      # ✏️ a home thing someone drew: there's one of it
                if made["kind"] != "home":
                    return {"error": "bad"}
                if made.get("sale"):
                    return {"error": ON_STALL}
                if any(i["key"] == key for r in rooms for i in r["items"]):
                    return {"error": f"Your {made['name']} is out already! Use ✋ Move my things to move it."}
                home["item_seq"] += 1
                item = {"id": home["item_seq"], "key": key, "art": made["art"], "name": made["name"]}
            elif not isinstance(key, str) or key not in pixel.FURNITURE or not pixel_has(entry, key):
                return {"error": "bad"}
            elif sum(i["key"] == key for r in rooms for i in r["items"]) >= pixel_copies(entry, key):
                name = pixel.FURNITURE[key]["name"]
                return {"error": f"{name}: all of yours are out! Buy another in the 🛍️ Shop, or use ✋ Move my things."}
            else:
                home["item_seq"] += 1
                item = {"id": home["item_seq"], "key": key}
        most, more = pixel_cap(entry, "items")
        if sum(i is not item for i in rooms[n]["items"]) >= most:
            return {"error": f"This room is full! It holds {most} things. Put it in another room. {more}"}
        for room in rooms:
            room["items"] = [i for i in room["items"] if i is not item]
        if item.get("wall"):            # a frame stays all on the wall
            x = max(22, min(pixel.PLACE_W - 22, x))
        elif data.get("wall") is True:  # 🧱 furniture or a drawn thing hung on the wall: y is how high up it is
            if made_code(entry, item["key"]):
                return {"error": "A thing with 💻 code stays on the floor, so you can click it. Put it on the floor."}
            item["onwall"] = True
            x = max(22, min(pixel.PLACE_W - 22, x))
        else:
            item.pop("onwall", None)
        item.update(x=round(x), y=round(y, 2))
        rooms[n]["items"].append(item)
    room_event("home", loc=home["id"])
    grew = home_grow(p)
    pixel_save_soon()
    return {"ok": True, "grew": grew} if grew else {"ok": True}


def room_buy(p, key):
    """Buys something in the shop. Furniture can be bought again and again: the rest just once."""
    if not isinstance(key, str):
        return {"error": "bad"}
    entry, item = pixel_entry(p), pixel.SHOP.get(key)
    if not item or key in entry["gifts"] or item["kind"] != "furniture" and key in entry["stuff"]:
        return {"error": "bad"}
    if item.get("xmas") and not winter():
        return {"error": "🎄 The Christmas shelf opens again next winter!"}
    if item["kind"] == "furniture":      # 🛋️ as many as the ⭐ level allows of each thing
        most, more = pixel_cap(entry, "copies")
        if entry["stuff"].count(key) >= most:
            return {"error": f"You have {most} {item['name']}s, the most for your level! {more}"}
    if item.get("needs") and item["needs"] not in entry["stuff"]:
        need = pixel.HOME_ROOMS[item["needs"]]
        return {"error": f"{item['name']} is underground! Build a {need['icon']} {need['name']} first."}
    if item["kind"] == "room":      # 🏗️ there has to be a spot for it in the house plan
        rooms = home_rooms(home_of(entry))
        rules = home_plan_rules(rooms + [{"key": key}])
        if home_free_spot([list(r["at"]) for r in rooms], None, rules["dug"], bool(item.get("deep"))) is None:
            return {"error": "There's no space under your house for another underground room. Build a room on the ground first, then dig under it!"
                    if item.get("deep") else "Your house is full! There's no space for another room."}
    if entry["coins"] < item["price"]:
        return {"error": f"You need {item['price'] - entry['coins']} more coins. A coding mission pays the most!"}
    entry["coins"] -= item["price"]
    entry["gifts" if item["kind"] == "wear" else "stuff"].append(key)
    if entry.get("wish") == key:
        entry["wish"] = None
    grew = None
    if item["kind"] == "room":
        home = home_of(entry)       # builds it now, so it has its number and its own look
        pixel_feed_add(f"⛏️ {hang_name(p)} dug a basement under their home!" if key == "r_basement" else
                       f"🔨 {hang_name(p)} built a {item['name'].lower()} onto their home!")
        room_event("home", loc=home["id"])      # the home gets longer
        grew = home_grow(p)
    if item.get("dream"):
        pixel_feed_add(f"🌟 {hang_name(p)} saved up for a {item['name'].lower()}!")
    if item.get("legend"):
        legend_feed(p, item["name"])
    won = [k for k in pixel_prizes(p) if pixel.FURNITURE.get(k, {}).get("set_prize")]     # 🧩 that was the last piece of a set
    pixel_save_soon()
    out = {"ok": True, "coins": entry["coins"], "gifts": pixel_owned(entry), "stuff": entry["stuff"]}
    if won:
        out["set_won"] = {"key": won[0], "name": pixel.FURNITURE[won[0]]["name"], "set": pixel_items.SETS[pixel.FURNITURE[won[0]]["set_prize"]]["name"]}
    return dict(out, grew=grew) if grew else out


def no_wait(p):
    """👑 ej's admin account skips every personal wait and cooldown. Kids keep theirs."""
    return bool(pixel_entry(p).get("admin"))


def pixel_ej_powers(p):
    """👑 ej's teacher powers: every thing to wear, every piece of furniture, wall, floor and collar,
    legend eggs, top ⭐ level and lots of coins. Only reachable from the server's own computer."""
    entry = pixel_entry(p)
    top = max(level for level, _ in pixel_items.LEVEL_ROAD)
    while pixel.pal_level(entry["earned"])[0] < top:
        entry["earned"] += 100
    entry["spun"] = max(entry.get("spun", 0), top - 1)      # no pile of level-up wheels
    entry["coins"] = max(entry["coins"], 99999)
    owned = set(pixel_owned(entry))
    entry["gifts"] += [k for k in pixel.GIFTS if k not in owned]
    entry["stuff"] += [k for k, item in pixel.SHOP.items()
                       if item["kind"] in ("furniture", "wall", "floor") and not item.get("needs") and k not in entry["stuff"]]
    entry["collars"] += [k for k in pixel.PET_COLLARS if k not in entry["collars"]]
    while len(entry["eggs"]) < pixel.EGG_MAX and len(entry["pets"]) + len(entry["eggs"]) < pixel.PET_MAX:
        entry["eggs"].append({"egg": "legend", "warm": 0})
    # 🔓 every mission done with all 3 stars, its Your turn and its Fix it: that opens every mission,
    # the Free stage, My card, every 🪄 magic as SUPER and every title, with no coding needed
    for lv in pixel.LEVELS:
        entry["solved"][lv["key"]] = [True, True, True]
    entry["remixed"] += [lv["key"] for lv in pixel.LEVELS if lv["key"] not in entry["remixed"]]
    entry["fixed"] += [lv["key"] for lv in pixel.LEVELS if lv["fix"] and lv["key"] not in entry["fixed"]]
    entry["reached"] = pixel.LEVEL_ORDER[-1]
    entry.update(admin=True, tabs_all=True, hang_let_in=True, title="all", prize_hello=True, magic_hello=True, news=pixel.NEWS)
    lesson = pixel_class.get("lesson")
    if lesson and p["id"] not in lesson["let_go"]:      # a 🔒 lesson lock never holds ej back
        lesson["let_go"].append(p["id"])
    entry["wear"]["ride"] = "kingdragon"
    pixel_prizes(p)
    save_state()
    return {"ok": True}


def legend_feed(p, name):
    """👑 The whole class hears when someone gets a Legendary thing: it's what makes it worth saving for."""
    pixel_feed_add(f"👑 {hang_name(p)} got the LEGENDARY {name}!")


def room_mystery(p):
    """🎁 A Mystery box from the Shop: something to wear from the gift boxes that the student
    doesn't have yet. It's only sold while there's something left to find."""
    entry = pixel_entry(p)
    left = [k for k in pixel.BOX_GIFTS if k not in pixel_owned(entry)]
    if not left:
        return {"error": "You have every mystery thing already! 🎉"}
    if entry["coins"] < pixel.MYSTERY_PRICE:
        return {"error": f"You need {pixel.MYSTERY_PRICE - entry['coins']} more coins. A coding mission pays the most!"}
    entry["coins"] -= pixel.MYSTERY_PRICE
    key = random.choice(left)
    entry["gifts"].append(key)
    pixel_save_soon()
    return {"ok": True, "key": key, "name": pixel.GIFTS[key]["name"], "coins": entry["coins"],
            "gifts": pixel_owned(entry), "left": len(left) - 1}


def room_wish(p, key):
    """The one thing in the shop a student is saving up for, or None to stop. The coin
    bar shows how close they are."""
    entry, item = pixel_entry(p), pixel.SHOP.get(key)
    if key is not None and (not item or key in entry["gifts"] or item["kind"] != "furniture" and key in entry["stuff"]):
        return {"error": "bad"}
    entry["wish"] = key
    pixel_save_soon()
    return {"ok": True, "wish": key}


def room_fish(p, spot, data):
    """Fishing off the pier at the Beach: cast, wait for a bite, then reel it in in time."""
    now, pier = time.time(), hang_places().index("beach") * pixel.PLACE_W + pixel.FISH_X
    if data.get("action") == "cast":
        if spot["loc"] or abs(spot["x"] - pier) > 40:
            return {"error": "Walk to the pier at the Beach first."}
        wait = random.uniform(*pixel.FISH_WAIT)
        spot["bite"] = now + wait
        room_event("cast", seat=spot["seat"])
        return {"ok": True, "wait": wait}
    bite = spot.pop("bite", None)
    if bite is None:
        return {"error": "Cast your line first."}
    if now < bite:
        return {"ok": True, "missed": "Too soon! It swam away."}
    if now > bite + pixel.FISH_BITE:
        return {"ok": True, "missed": "Too slow! It got away."}
    entry = pixel_entry(p)
    kind = random.choices(list(pixel.FISH), weights=[f[2] for f in pixel.FISH.values()])[0]
    new = kind not in entry["fish"]
    entry["fish"][kind] = entry["fish"].get(kind, 0) + 1
    coins, earned = pixel_pay(p, pixel.COINS_FISH + (pixel.COINS_NEW_FISH if new else 0)), []
    if len(entry["fish"]) == len(pixel.FISH):
        pixel_badge(p, "angler", earned)
    room_event("fished", seat=spot["seat"], icon=pixel.FISH[kind][0])
    day, kid = pixel_day(), pixel_day_kid(p)
    day["fish"] += 1
    kid["fish"] += 1
    day_job(p, "fish")
    pixel_save_soon()
    return {"ok": True, "fish": kind, "new": new, "coins": coins, "badges": earned}


def room_number(value, low, high):
    return max(low, min(high, value)) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def room_my_move(p, spot):
    room, entry, now = pixel_room, pixel_entry(p), time.time()
    move = entry["move"]
    if not move:
        return {"error": "Finish the My Move mission first."}
    if now < spot.get("move_until", 0):
        return {"error": "wait"}
    lo, hi = room_span(spot)
    steps, spot["x"], ms = pixel.stage_move(move["steps"], spot["x"], room["words"], hi, min_x=lo)
    spot["rest"] = None
    spot["move_until"] = now + (ms / 1000 if no_wait(p) else max(pixel.MOVE_GAP, ms / 1000))
    spot["claps"] = 0
    room_event("mymove", seat=spot["seat"], by=spot["name"], title=move["title"], steps=steps,
               loop=move["loop"], big=move["big"], ms=ms)
    if now - spot.get("filled", 0) >= pixel.MOVE_POINT_GAP:
        spot["filled"] = now
        hang_fill(pixel.MOVE_POINTS)
    return {"ok": True, "ms": ms}


def codebar_view(entry):
    """⌨️ What this student can type in the Hang out's code bar (pixel_codebar.py)."""
    return dict(pixel_codebar.codebar_open(entry["solved"]), coins=pixel_codebar.CODEBAR_COINS,
                hints=[pixel_codebar.codebar_hint(c) for c in pixel_codebar.codebar_open(entry["solved"])["can"]])


def room_codebar(p, spot, data):
    """⌨️ One line of Python typed under the picture: this student's pal does it, for everyone in the same place."""
    entry, now = pixel_entry(p), time.time()
    left = max(spot.get("codebar_until", 0), spot.get("move_until", 0)) - now
    if left > 0 and not no_wait(p):
        return {"error": f"Your pal is still busy. Try again in {math.ceil(left)} second{'s' if math.ceil(left) != 1 else ''}.", "wait": math.ceil(left)}
    spot["codebar_until"] = now + pixel_codebar.CODEBAR_GAP           # a miss waits too, so the bar can't be hammered
    out = pixel_codebar.codebar_run(data.get("code"), entry["solved"], pixel_room["words"])
    if "error" in out:
        return {"error": out["error"]}
    lo, hi = room_span(spot)
    steps, spot["x"], ms = pixel.stage_move(out["steps"], spot["x"], True, hi, pixel_codebar.CODEBAR_MS, min_x=lo)     # the words were checked in codebar_run
    spot["rest"] = None
    spot["move_until"] = now + ms / 1000
    spot["codebar_until"] = now + max(pixel_codebar.CODEBAR_GAP, ms / 1000)
    spot["claps"] = 0
    room_event("mymove", seat=spot["seat"], by=spot["name"], title=data["code"].strip(), steps=steps, loop=False, big=False, ms=ms, codebar=True)
    used = entry.setdefault("codebar", [])                            # ⌨️ the different commands paid for so far
    new = [name for name in out["used"] if name not in used]
    used.extend(new)
    coins = pixel_pay(p, pixel_codebar.CODEBAR_COINS * len(new), play=False) if new else 0
    if new:
        pixel_save_soon()
    return {"ok": True, "ms": ms, "new": new, "coins": coins}


def room_perform(p, spot, data):
    """🎤 A student's Free stage show, played by their pal for everyone in the Hang out.
    Only the steps the Hang out can show are kept, words follow the My Move rule, and
    it's capped at about 20 seconds."""
    room, entry, now = pixel_room, pixel_entry(p), time.time()
    if not pixel_free_open(entry):
        return {"error": "The 🎬 Free stage opens when you finish My Move. Finish My Move first."}
    show = data.get("show")
    if show is not None:
        if type(show) is not int or not 0 <= show < len(entry["free_shows"]):
            return {"error": "That show isn't there. Open the 🎬 Free stage and pick one."}
        code = entry["free_shows"][show]
    else:
        code = entry["free_code"]
        if not code.strip() and entry["free_shows"]:
            code = entry["free_shows"][0]
    if not code.strip():
        return {"error": "There's no show to perform yet. Make one on the 🎬 Free stage first."}
    if now < spot.get("move_until", 0) or now < entry.get("perform_until", 0):
        return {"error": "One thing at a time! Wait for your pal to finish this one."}
    wait = PERFORM_GAP - (now - entry.get("performed", 0))
    if wait > 0 and not no_wait(p):
        return {"error": f"One show at a time! Your next show can start in {math.ceil(wait)} seconds."}
    lv = dict(pixel.FREE, commands=pixel.free_commands(pixel.LEVEL_ORDER[pixel_frontier(entry)]),
              setup=pixel.free_setup(pixel_stars(entry)))
    out = pixel.run_level(lv, code, pixel_pal(entry), seed=random.randrange(10 ** 6))
    if out["error"]:
        return {"error": f"{out['error']} Fix it on the 🎬 Free stage first.", "line": out["line"]}
    steps = pixel.compile_move(out["steps"])
    lo, hi = room_span(spot)
    steps, spot["x"], ms = pixel.stage_move(steps, spot["x"], room["words"], hi, max_ms=pixel.PERFORM_MS, min_x=lo)
    if not steps:
        return {"error": "That show has nothing the Hang out can show yet. Add a move on the 🎬 Free stage first."}
    spot.update(rest=None, claps=0, move_until=now + ms / 1000 + .7)
    entry["performed"], entry["perform_until"], entry["active"] = now, now + ms / 1000, int(now)
    day, kid = pixel_day(), pixel_day_kid(p)
    day["shows"] += 1
    kid["shows"] += 1
    if day["first_show"] is None:
        day["first_show"] = {"pid": p["id"]}
    earned = []
    pixel_badge(p, "showtime", earned)
    room_event("mymove", seat=spot["seat"], by=spot["name"], title="Showtime!", steps=steps,
               loop=False, big=False, ms=ms, perform=True)
    pixel_save_soon()
    return {"ok": True, "ms": ms, "badges": earned}


def class_show_steps(steps):
    """A Free stage show's full steps for the projector, with say() and friend_say()
    following the same public-screen words rule as the Hang out: only tap-list words
    show unless the teacher has let students type their own."""
    return [dict(s) for s in steps
            if s["do"] not in ("say", "friend_say") or pixel_room["words"] or s["text"] in pixel.ROOM_SAYS]


def pixel_big_show(data):
    """🎬 Play one student's Free stage show, full size, on the projector. The same
    runner and pal as 🎤 Show my friends, but the projector's stage can show the
    scenes, friends, weather and notes the Hang out leaves out."""
    who = data.get("name")
    p = next((q for q in players.values() if q.get("pixel") and q["name"] == who), None)
    if not p:
        return {"error": "No student with that name. Refresh the page and try again."}
    entry = pixel_entry(p)
    code = entry["free_code"]
    if not code.strip() and entry["free_shows"]:
        code = entry["free_shows"][0]
    if not code.strip():
        return {"error": f"{p['name']} has no Free stage show yet. They can make one on the 🎬 Free stage first."}
    if not pixel_free_open(entry):
        return {"error": f"The 🎬 Free stage isn't open for {p['name']} yet. They finish My Move first."}
    lv = dict(pixel.FREE, commands=pixel.free_commands(pixel.LEVEL_ORDER[pixel_frontier(entry)]),
              setup=pixel.free_setup(pixel_stars(entry)))
    out = pixel.run_level(lv, code, pixel_pal(entry), seed=random.randrange(10 ** 6))
    if out["error"]:
        return {"error": f"{p['name']}'s show isn't ready: {out['error']} Ask them to fix it on the 🎬 Free stage first."}
    steps = class_show_steps(out["steps"])
    if not steps:
        return {"error": f"{p['name']}'s show has nothing to play yet. Ask them to add a move on the 🎬 Free stage."}
    pixel_bigshow["n"] += 1
    show = {"show_id": pixel_bigshow["n"], "name": p["name"], "by": p["name"], "code": code,
            "steps": steps, "pal": room_compact(pixel_pal(entry))}
    pixel_bigshow["show"] = show
    room_event("bigshow", **show)
    return {"ok": True, "name": p["name"], "steps": len(steps)}


def room_high_five(p, spot, other_seat, again=False):
    """Your pal goes over and high-fives theirs. A first high-five is a new friend for both."""
    room, now = pixel_room, time.time()
    found = next(((pid, s) for pid, s in room["here"].items() if s["seat"] == other_seat), None)
    if not found or found[1] is spot or found[1]["loc"] != spot["loc"]:
        return {"error": "bad"}
    if now - spot.get("fived", 0) < FIVE_GAP and not again and not no_wait(p):
        return {"error": "wait"}
    spot["fived"] = now
    other = found[1]
    lo, hi = room_span(spot)
    spot["x"] = max(lo, min(hi, other["x"] + (-24 if spot["x"] <= other["x"] else 24)))
    spot["y"] = other["y"]
    spot["rest"] = None
    fresh, earned = [], []
    for me, them, row in ((p, players.get(found[0]), spot), (players.get(found[0]), p, other)):
        if not me or not them or hang_name(them) in pixel_entry(me)["friends"]:
            continue
        pixel_entry(me)["friends"].append(hang_name(them))
        pixel_pay(me, pixel.COINS_FRIEND)
        fresh.append(row["seat"])
        if len(pixel_entry(me)["friends"]) >= FIVES_FOR_BADGE:
            pixel_badge(me, "fives", earned if me is p else None)
    halves = shake_of(p, players[found[0]]) if found[0] in players else (None, None)      # 🤝 their secret handshake
    more = {} if pixel_class.get("bolt_off") else {"parts": [seat for seat, half in zip((spot["seat"], other["seat"]), halves) if half]}
    if all(halves):
        more["shake"] = halves
    room_event("five", seat=spot["seat"], other=other["seat"], x=spot["x"], y=spot["y"], fresh=fresh, **more)
    day_job(p, "five", who=other["real"])
    pixel_save_soon()
    return {"ok": True, "badges": earned, "friends": pixel_entry(p)["friends"]}


def room_catch(p, spot, star):
    """The first pal to reach a star gets it."""
    shower, now = pixel_room["shower"], time.time()
    if not shower or spot["loc"] or not any(s["id"] == star for s in shower["stars"]):
        return {"error": "gone"}
    shower["stars"] = [s for s in shower["stars"] if s["id"] != star]
    spot["combo"] = spot.get("combo", 0) + 1 if now - spot.get("caught", 0) <= COMBO_SECONDS else 1
    spot["caught"] = now
    room_event("catch", seat=spot["seat"], star=star, combo=spot["combo"])
    earned = []
    if spot["combo"] >= COMBO_FOR_BADGE:
        pixel_badge(p, "catcher", earned)
        pixel_save_soon()
    return {"ok": True, "badges": earned}


def room_find(p, spot, key):
    """A gem in the world. Each student finds each one once."""
    entry = pixel_entry(p)
    if key not in pixel.HANG_FINDS or key[:-1] not in hang_places() or spot["loc"]:
        return {"error": "bad"}
    earned = []
    if key not in entry["found"]:
        entry["found"].append(key)
        pixel_pay(p, pixel.COINS_GEM)
        day_job(p, "gem")
        room_event("found", seat=spot["seat"])
        day, kid = pixel_day(), pixel_day_kid(p)
        day["gems"] += 1
        kid["gems"] += 1
        if set(entry["found"]) >= set(pixel.HANG_FINDS):       # (gems from places that have gone don't count)
            pixel_badge(p, "treasure", earned)
        pixel_save_soon()
    return {"ok": True, "found": len(set(entry["found"]) & set(pixel.HANG_FINDS)), "badges": earned}


PLACE_WORDS = {"park": "Park", "wedding": "Wedding", "beach": "Beach", "night": "Night", "snowy": "Snowy hill", "candy": "Candy land", "space": "Outer space",
               "sea": "Under the sea", "petpark": "Pet Park", "market": "Market Street", "street": "Market Street", "artpark": "Art Park", "court": "Court room", "pizza": "Pizza place", "school": "School", "doctor": "Pal doctor", "workshop": "Santa's workshop", "museum": "Museum", "village": "Snow Village", "cavern": "Crystal cave", "funpark": "Fun Park"}


def chests_today(entry):
    """Which chests this student has opened today. Every chest locks again the next day."""
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    if entry["chests"].get("day") != today:
        entry["chests"] = {"day": today, "open": []}
    return entry["chests"]


def chests_view(entry):
    mine = chests_today(entry)
    view = []
    for place, (x, deep) in pixel.CHEST_SPOTS.items():
        job = pixel.chest_job(place, mine["day"])
        view.append({"place": place, "x": x, "deep": deep, "open": place in mine["open"], "job": job["job"],
                     "icons": pixel.race_icons(job["want"], job.get("notes")), "chips": job.get("chips", []),
                     "loops": job.get("loops", 0), "hint": job["answer"],
                     "words": pixel.race_words(job["want"], job.get("notes")), "moves": pixel.chest_chips(job)})
    return view


def chest_counts():
    """How many students have opened each chest today, for the projector and the teacher."""
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    counts = dict.fromkeys(pixel.CHEST_SPOTS, 0)
    for q in players.values():
        mine = (q.get("pixel") or {}).get("chests") or {}
        if mine.get("day") == today:
            for place in mine["open"]:
                counts[place] += 1
    return counts


def room_chest(p, spot, data):
    """🧰 Code opens a chest: today's puzzle for that place. The pal does the code for everyone."""
    place, code, now = data.get("place"), data.get("code"), time.time()
    game = pixel_room.get("game")
    if not isinstance(place, str) or place not in pixel.CHEST_SPOTS or place not in hang_places() or spot["loc"]:
        return {"error": "bad"}
    if game and spot["seat"] in game.get("joined", ()) and game["phase"] in ("hiding", "playing"):
        return {"error": "Finish the game first!"}
    if not isinstance(code, str) or len(code) > CODE_MAX:
        return {"error": "That code is too long for a chest."}
    if now - spot.get("chest_ran", 0) < CODE_RUN_GAP:
        return {"error": "One moment..."}
    spot["chest_ran"] = now
    entry = pixel_entry(p)
    mine = chests_today(entry)
    if place in mine["open"]:
        return {"ok": True, "open": True, "message": "This chest is open! It locks again tomorrow with a new puzzle."}
    job = pixel.chest_job(place, mine["day"])
    out = pixel.race_check(job, code, "The chest wants")
    if not out["ok"]:
        return {"ok": True, "open": False, "message": out["message"], "line": out["line"]}
    first = not chest_counts()[place]
    mine["open"].append(place)
    entry["chest_count"] += 1
    coins = pixel_pay(p, pixel.CHEST_COINS, play=False)
    power_charge(p, "code")
    day_job(p, "chest")
    code_spotlight(spot, job, out["steps"], now, "🧰 Opened a chest!", False)
    if job.get("pets") and spot.get("pet"):        # 🐾 the pet does the job's first trick too
        trick = next((w[4:] for w in job["want"] if w.startswith("pet_")), "hop")
        room_event("pettrick", seat=spot["seat"], name=trick)
    if len(mine["open"]) == len([place for place in hang_places() if place in pixel.CHEST_SPOTS]):
        pixel_feed_add(f"🧰 {hang_name(p)} opened every chest today!")
    elif first:
        pixel_feed_add(f"🧰 {hang_name(p)} was first to code open the {PLACE_WORDS[place]} chest today!")
    pixel_save_soon()
    return {"ok": True, "open": True, "coins": coins, "today": len(mine["open"]), "count": entry["chest_count"],
            "message": f"🧰 It's open! +{coins} 🪙 Watch your pal."}


# ---- ❄️ The Snow Village: a class tree, a snowman rolled together, and presents to find --------
def presents_today(entry):
    """Which of today's presents this student has found. They're new every day."""
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    if entry["presents"].get("day") != today:
        entry["presents"] = {"day": today, "found": []}
    return entry["presents"]


def winter_view(entry):
    if not winter():
        return {"on": False}
    mine = presents_today(entry)
    doors = entry.get("doors", [])
    return {"on": True, "count": entry["present_count"], "snowballs": entry["snowballs"],
            "doors": len(doors), "door_today": pixel_day_name() in doors, "of": pixel.WINTER_DOORS,
            "door_prizes": {**{g["goal"][1]: g["name"] for g in pixel.GIFTS.values() if (g.get("goal") or [""])[0] == "doors"},
                            **{n: f"🔮 {pixel.FURNITURE[k]['name']} for your home" for n, k in pixel.DOOR_HOME.items()},
                            **{n: f"{pixel.STALL_DECOS[k]} stall" for k, n in pixel.STALL_DECO_DOORS.items()}},
            "presents": [dict(spot, found=i in mine["found"]) for i, spot in enumerate(pixel.presents_on(mine["day"]))]}


def snowman():
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    man = pixel_class.setdefault("snowman", {})
    if man.get("day") != today:
        man.update(day=today, balls=0, built=0)
    return man


def snowman_view():
    man = snowman()
    return {"balls": man["balls"], "need": pixel.SNOWMAN_BALLS, "built": man["built"]}


def tree_rows():
    """The class tree's ornaments as everyone sees them. Who hung each one stays on the server."""
    return [{"by": r["by"], "pal": r["pal"]} for r in pixel_class.get("tree", [])]


def tree_unhang(test):
    tree = pixel_class.get("tree", [])
    if any(test(r) for r in tree):
        pixel_class["tree"] = [r for r in tree if not test(r)]
        room_event("tree", loc=0, tree=tree_rows())
        pixel_save_soon()


def village_left():
    return hang_places().index(pixel.VILLAGE) * pixel.PLACE_W if winter() else None


def room_present(p, spot, i):
    """🎁 A pal stood on one of today's presents."""
    entry, left = pixel_entry(p), village_left()
    if left is None or spot["loc"] or not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(pixel.PRESENT_PLACES):
        return {"error": "bad"}
    mine = presents_today(entry)
    present = pixel.presents_on(mine["day"])[i]
    if present["place"] not in hang_places():
        return {"error": "bad"}
    x = hang_places().index(present["place"]) * pixel.PLACE_W + present["x"]
    if abs(spot["x"] - x) > 40:
        return {"error": "Walk to the present first!"}
    if i in mine["found"]:
        return {"ok": True, "found": len(mine["found"])}
    mine["found"].append(i)
    entry["present_count"] += 1
    coins = pixel_pay(p, pixel.COINS_PRESENT)
    room_event("fx", loc=0, seat=spot["seat"], name="stars", x=spot["x"])
    if len(mine["found"]) == len(pixel.PRESENT_PLACES):
        pixel_feed_add(f"🎁 {hang_name(p)} found all of today's presents!")
    pixel_save_soon()
    return {"ok": True, "found": len(mine["found"]), "of": len(pixel.PRESENT_PLACES), "count": entry["present_count"], "coins": coins}


def room_snowball(p, spot):
    """⛄ One snowball rolled onto the class snowman. Enough of them finish it, for everyone."""
    left, now = village_left(), time.time()
    if left is None or spot["loc"] or abs(spot["x"] - left - pixel.SNOWMAN_X) > pixel.SNOWMAN_REACH:
        return {"error": "Walk to the snowman in the Snow Village first!"}
    if now - spot.get("snowballed", 0) < pixel.SNOWBALL_GAP and not no_wait(p):
        return {"error": "wait"}
    spot["snowballed"] = now
    entry, man = pixel_entry(p), snowman()
    entry["snowballs"] += 1
    man["balls"] += 1
    done = man["balls"] >= pixel.SNOWMAN_BALLS
    if done:
        man["balls"] = 0
        man["built"] += 1
        if man["built"] <= pixel.SNOWMAN_POINTS_DAY:
            hang_fill(pixel.SNOWMAN_POINTS)
        pixel_feed_add(f"⛄ The class built a snowman! That's {man['built']} today.")
    room_event("snowman", loc=0, seat=spot["seat"], done=done, x=left + pixel.SNOWMAN_X, **snowman_view())
    pixel_save_soon()
    return {"ok": True, "done": done, "snowballs": entry["snowballs"]}


def room_ornament(p, spot, data):
    """🎄 Hangs a copy of one of a student's drawings on the class tree, in place of the one they hung before."""
    entry = pixel_entry(p)
    drawing = next((d for d in entry["drawings"] if d["key"] == data.get("key") and set(d["frames"][0]) != {"."}), None)
    if not winter() or not drawing:
        return {"error": "bad"}
    tree = [r for r in pixel_class.get("tree", []) if r["owner"] != p["id"]][-(pixel.TREE_MAX - 1):]
    tree.append({"owner": p["id"], "by": hang_name(p), "key": drawing["key"], "pal": room_compact(drawing)})
    pixel_class["tree"] = tree
    room_event("tree", loc=0, tree=tree_rows())
    if spot:
        room_event("fx", loc=0, seat=spot["seat"], name="stars", x=spot["x"])
    pixel_save_soon()
    return {"ok": True, "count": len(tree)}


def room_placed_row(row, p=None, left=0):
    """A placed drawing as students see it. The owner's id stays on the server. `left`
    is where its room starts, for a drawing at home."""
    owner = players.get(row["owner"])
    coded = bool(owner and pixel_entry(owner)["things"].get(row["key"]))
    return dict({k: row[k] for k in ("id", "y", "by", "pal")}, x=row["x"] + left, mine=bool(p and row["owner"] == p["id"]),
                coded=coded, look=row.get("look"))


def thing_compact(drawing):
    """A placed drawing: like a pal in the room, with a few frames for pose() and play()."""
    return dict(room_compact(drawing), frames=drawing["frames"][:pixel.THING_FRAMES],
                names=(drawing.get("names") or [])[:pixel.THING_FRAMES])


# ---- Things students draw and code ----------------------------------------------------
def thing_rows(p):
    """Every copy of this student's drawings out in the world or at home, with where it
    is and where its room starts."""
    home = home_of(pixel_entry(p))
    return ([(0, r, 0) for r in pixel_class.get("placed", []) if r["owner"] == p["id"]]
            + [(home["id"], r, room_left(home, n)) for n, room in enumerate(home_rooms(home)) for r in room["art"]])


def thing_save(p, data):
    entry, key = pixel_entry(p), data.get("key")
    code = data.get("code")
    if not any(d["key"] == key for d in entry["drawings"]) or not isinstance(code, str) or len(code) > pixel.MAX_CODE:
        return {"error": "bad"}
    if code.strip():
        entry["things"][key] = code
    else:
        entry["things"].pop(key, None)
    for loc, row, left in thing_rows(p):
        if row["key"] == key:
            row.pop("look", None)          # a new program starts from the drawing as it was drawn
            row["clicks"] = 0
            room_event("recode", loc=loc, item=room_placed_row(row, left=left))
    home_grow(p)                            # a drawing with code counts more
    pixel_save_soon()
    return {"ok": True}


def thing_poke(p, spot, data):
    """Someone clicked a coded thing. Its program runs and everyone in that place sees it."""
    now = time.time()
    host = home_owner(spot["loc"]) if spot["loc"] else None
    rows = [r for room in home_rooms(home_of(pixel_entry(host))) for r in room["art"]] if host else [] if spot["loc"] else pixel_class.get("placed", [])
    piece = data.get("piece")
    if host and type(piece) is int and piece > MADE_ROW:
        return made_poke(p, spot, host, piece - MADE_ROW)
    row = next((r for r in rows if r["id"] == piece), None)
    owner = row and players.get(row["owner"])
    code = owner and pixel_entry(owner)["things"].get(row["key"])
    if not code:
        return {"error": "bad"}
    if now - spot.get("poked", 0) < pixel.THING_GAP and not no_wait(p):
        return {"error": "wait"}
    spot["poked"] = now
    row["clicks"] = row.get("clicks", 0) + 1
    drawing = next((d for d in pixel_entry(owner)["drawings"] if d["key"] == row["key"]), row["pal"])
    out = pixel.run_thing(code, drawing, row["clicks"], seed=row["id"])
    if out["error"]:
        return {"error": f"{row['by']}'s code has a bug, so nothing happened." if owner is not p else out["error"], "line": out["line"]}
    steps, row["look"] = pixel.thing_steps(out["steps"], len(row["pal"]["frames"]), pixel_room["words"], row.get("look"))
    room_event("poke", loc=spot["loc"], piece=row["id"], seat=spot["seat"], steps=steps, look=row["look"])
    pixel_save_soon()
    return {"ok": True}


def made_poke(p, spot, host, n):
    """Someone clicked a coded ✏️ home thing: its on_click runs and everyone in the home sees it."""
    now, entry = time.time(), pixel_entry(host)
    item = next((i for r in home_rooms(home_of(entry)) for i in r["items"] if i["id"] == n), None)
    code = item and made_code(entry, item["key"])
    if not code:
        return {"error": "bad"}
    if now - spot.get("poked", 0) < pixel.THING_GAP and not no_wait(p):
        return {"error": "wait"}
    spot["poked"] = now
    item["clicks"] = item.get("clicks", 0) + 1
    out = pixel.run_thing(code, made_pal(item["art"]), item["clicks"], seed=n)
    if out["error"]:
        return {"error": f"{hang_name(host)}'s code has a bug, so nothing happened." if host is not p else out["error"], "line": out["line"]}
    steps, item["look"] = pixel.thing_steps(out["steps"], 1, pixel_room["words"], item.get("look"))
    room_event("poke", loc=spot["loc"], piece=MADE_ROW + n, seat=spot["seat"], steps=steps, look=item["look"])
    pixel_save_soon()
    return {"ok": True}


def room_unplace(test):
    placed = pixel_class.get("placed", [])
    gone = [r["id"] for r in placed if test(r)]
    if gone:
        pixel_class["placed"] = [r for r in placed if r["id"] not in gone]
        room_event("unplace", loc=0, ids=gone)
        pixel_save_soon()


def home_unplace(p, test):
    """Takes down drawings this student hung up at home, in any room."""
    home = home_of(pixel_entry(p))
    for room in home_rooms(home):
        gone = [r["id"] for r in room["art"] if test(r)]
        if gone:
            room["art"] = [r for r in room["art"] if r["id"] not in gone]
            room_event("unplace", loc=home["id"], ids=gone)
            pixel_save_soon()


def room_place(p, spot, data):
    """Leaves a copy of one of this student's drawings out in the world."""
    entry, now = pixel_entry(p), time.time()
    drawing = next((d for d in entry["drawings"] if d["key"] == data.get("key") and set(d["frames"][0]) != {"."}), None)
    x, y = room_number(data.get("x"), *room_span(spot)), room_number(data.get("y"), 0, 1)
    if not drawing or x is None or y is None:
        return {"error": "bad"}
    if now - spot.get("placed", 0) < pixel.PLACE_GAP and not no_wait(p):
        return {"error": "wait"}
    if not spot["loc"] and hang_places()[int(x // pixel.PLACE_W)] == pixel_bolt.CAVE:
        return {"error": "The cave shuts later, so drawings can't stay here. Try outside!"}
    spot["placed"] = now
    if spot["loc"]:
        home = home_of(entry)
        if spot["loc"] != home["id"]:
            return {"error": "You can put drawings up in your own home, or outside."}
        n = home_room_at(home, x)
        if n is None:
            return {"error": "bad"}
        room, left = home_rooms(home)[n], room_left(home, n)
        if len(room["art"]) >= pixel_cap(entry, "art")[0]:
            home_unplace(p, lambda r: r["id"] == room["art"][0]["id"])
        every = [r["id"] for each in home_rooms(home) for r in each["art"]]       # numbered across the whole home
        x = max(8, min(pixel.PLACE_W - 8, x - left))
        if n == 0:
            x = max(pixel.HOME_FRONT, x)                                # a drawing keeps clear of the door too
        row = {"id": 1 + max(every, default=0), "owner": p["id"], "key": drawing["key"], "by": p["name"],
               "x": round(x), "y": round(y, 2), "pal": thing_compact(drawing)}
        room["art"].append(row)
        room_event("place", seat=spot["seat"], item=room_placed_row(row, left=left))
        home_grow(p)
        pixel_save_soon()
        return {"ok": True}
    mine = [r["id"] for r in pixel_class.get("placed", []) if r["owner"] == p["id"]]
    if len(mine) >= pixel.PLACED_EACH:
        room_unplace(lambda r: r["id"] == mine[0])
    placed = pixel_class.setdefault("placed", [])
    if len(placed) >= pixel.PLACED_ALL:
        oldest = placed[0]["id"]
        room_unplace(lambda r: r["id"] == oldest)
        placed = pixel_class["placed"]
    row = {"id": 1 + max((r["id"] for r in placed), default=0), "owner": p["id"], "key": drawing["key"], "by": p["name"],
           "x": round(x), "y": round(y, 2), "pal": thing_compact(drawing)}
    placed.append(row)
    room_event("place", seat=spot["seat"], item=room_placed_row(row))
    pixel_save_soon()
    return {"ok": True}


def room_placed_counts():
    """Drawings each student has out where everyone sees them: in the world, and on the ❄️ class tree."""
    counts = {}
    for row in pixel_class.get("placed", []):
        counts[row["by"]] = counts.get(row["by"], 0) + 1
    for row in pixel_class.get("tree", []):
        name = players.get(row["owner"], {}).get("name", row["by"])
        counts[name] = counts.get(name, 0) + 1
    return counts


def room_wear(p, spot, slot, item):
    entry = pixel_entry(p)
    if item is not None and not isinstance(item, str):
        return {"error": "bad"}
    gift = pixel.GIFTS.get(item)
    own = next((w for w in entry["mywear"] if w["key"] == item), None)
    if slot not in pixel.ROOM_SLOTS or (item is not None and not (gift and gift["slot"] == slot and item in pixel_owned(entry))
                                        and not (own and own["slot"] == slot)):
        return {"error": "bad"}
    if own and own.get("sale"):
        return {"error": ON_STALL}
    if item is None:
        entry["wear"].pop(slot, None)
    else:
        entry["wear"][slot] = item
    if spot and slot == "ride" and item != TRAIN_RIDE:
        train_drop(spot)
    wear_show(spot, entry)
    pixel_save_soon()
    return {"ok": True}


def wear_show(spot, entry):
    """Everyone sees what a student has on now."""
    if spot:
        spot["wear"], spot["wear_art"] = dict(entry["wear"]), wear_art(entry)
        room_event("wear", seat=spot["seat"], wear=spot["wear"], wear_art=spot["wear_art"])


def room_sew(p, spot, data):
    """✏️ Turns a copy of one of a student's drawings into a hat or a face thing, and puts it on."""
    entry = pixel_entry(p)
    slot = data.get("slot")
    drawing = next((d for d in entry["drawings"] if d["key"] == data.get("key")), None)
    art = drawing and pixel.wear_cut(drawing)
    if slot not in pixel.MY_WEAR_SLOTS or not art:
        return {"error": "Pick a drawing first."}
    if len(entry["mywear"]) >= pixel.MY_WEAR_MAX:
        return {"error": f"You have {pixel.MY_WEAR_MAX} already! Throw one away first."}
    if entry["coins"] < pixel.MY_WEAR_PRICE:
        return {"error": f"You need {pixel.MY_WEAR_PRICE - entry['coins']} more coins. A coding mission pays the most!"}
    entry["coins"] -= pixel.MY_WEAR_PRICE
    entry["mywear_n"] = entry.get("mywear_n", 0) + 1
    item = {"key": f"my:{entry['mywear_n']}", "slot": slot, "name": drawing["title"] or "My drawing", "art": art}
    entry["mywear"].append(item)
    design_keep(entry, item)
    entry["wear"][slot] = item["key"]
    wear_show(spot, entry)
    pixel_save_soon()
    return {"ok": True, "item": item, "coins": entry["coins"], "mywear": entry["mywear"], "wear": entry["wear"], "designs": entry["designs"]}


def room_unsew(p, spot, key):
    entry = pixel_entry(p)
    if not any(w["key"] == key for w in entry["mywear"]):
        return {"error": "bad"}
    entry["mywear"] = [w for w in entry["mywear"] if w["key"] != key]
    entry["wear"] = {slot: k for slot, k in entry["wear"].items() if k != key}
    wear_show(spot, entry)
    pixel_save_soon()
    return {"ok": True, "mywear": entry["mywear"], "wear": entry["wear"]}


# ---- ✏️ Make a thing, and 🎁 hand it to a friend -------------------------------------------
# A student draws a snack, a toy, a home thing, a hat or a face thing on a little grid, and
# their pal walks it over to a friend nearby. Hats and face things live with the drawings
# from 🧢 Me ("mywear", keys "my:N"); the rest are in the bag ("made", keys "mk:N").
def made_item(entry, key):
    return next((m for m in entry["made"] if m["key"] == key), None) if isinstance(key, str) else None


def made_any(entry, key):
    """Something a student has made or been given: from the bag, or one of their drawings to wear."""
    return made_item(entry, key) or (next((w for w in entry["mywear"] if w["key"] == key), None) if isinstance(key, str) else None)


def hold_art(entry):
    held = made_item(entry, entry.get("holding"))
    return held["art"] if held else None


def hold_show(spot, entry):
    """Everyone sees the toy a student's pal is holding, or that it's put away."""
    if spot:
        spot["hold"] = hold_art(entry)
        room_event("hold", seat=spot["seat"], art=spot["hold"])


def made_art(rows):
    """A picture from the ✏️ Make grid, cut down to the squares that are drawn, or None."""
    inks = pixel.PAINT_INKS + "."
    n = len(rows) if isinstance(rows, list) else 0
    if n not in pixel.MADE_GRIDS or not all(isinstance(r, str) and len(r) == n and set(r) <= set(inks) for r in rows):
        return None
    return pixel.wear_cut({"size": n, "palette": list(pixel.PAINT_COLOURS), "frames": ["".join(rows)]})


def made_out(entry):
    return {"made": entry["made"], "mywear": entry["mywear"], "wear": entry["wear"], "holding": entry["holding"], "coins": entry["coins"],
            "designs": entry["designs"]}


# 🖼️ Every thing a student draws is kept as a design ("ds:N"), so they can make another one
# for a few coins after it's sold, eaten or given away. A thing made from it says so ("draw").
def design_keep(entry, item):
    entry["design_n"] = entry.get("design_n", 0) + 1
    design = {"key": f"ds:{entry['design_n']}", "kind": item.get("kind") or item["slot"], "name": item["name"], "art": item["art"]}
    if item.get("code"):
        design["code"] = item["code"]
    item["draw"] = design["key"]
    entry["designs"] = (entry["designs"] + [design])[-pixel.DESIGNS_MAX:]


def design_of(entry, key):
    return next((d for d in entry["designs"] if d["key"] == key), None) if isinstance(key, str) else None


def room_make_again(p, key):
    entry = pixel_entry(p)
    design = design_of(entry, key)
    if not design:
        return {"error": "bad"}
    full = made_full(entry, design["kind"])
    if full:
        return {"error": full}
    if entry["coins"] < pixel.MADE_COPY_PRICE:
        return {"error": f"You need {pixel.MADE_COPY_PRICE - entry['coins']} more coins. A coding mission pays the most!"}
    entry["coins"] -= pixel.MADE_COPY_PRICE
    item = made_new(entry, design["kind"], design["name"], design["art"], hang_name(p), design.get("code"))
    item["draw"] = design["key"]
    pixel_save_soon()
    return dict(made_out(entry), ok=True, item=item)


def room_design_forget(p, key):
    entry = pixel_entry(p)
    if not design_of(entry, key):
        return {"error": "bad"}
    entry["designs"] = [d for d in entry["designs"] if d["key"] != key]
    pixel_save_soon()
    return dict(made_out(entry), ok=True)


def made_full(entry, kind):
    """What to say when there's no room for another thing of this kind, or None."""
    if kind in pixel.MY_WEAR_SLOTS and len(entry["mywear"]) >= pixel.MY_WEAR_MAX:
        return f"You have {pixel.MY_WEAR_MAX} things to wear already! Give one away, or throw one away in 🧢 Me."
    most, more = pixel_cap(entry, "bag")
    if kind not in pixel.MY_WEAR_SLOTS and len(entry["made"]) >= most:
        return f"Your bag is full! It holds {most} things. Give one away, or eat a snack. {more}"
    return None


def made_new(entry, kind, name, art, by, code=None):
    """A new thing with a student's things, with its own key. A home thing can have code."""
    if kind in pixel.MY_WEAR_SLOTS:
        entry["mywear_n"] = entry.get("mywear_n", 0) + 1
        item = {"key": f"my:{entry['mywear_n']}", "slot": kind, "name": name, "art": art, "by": by}
        entry["mywear"].append(item)
    else:
        entry["made_n"] = entry.get("made_n", 0) + 1
        item = {"key": f"mk:{entry['made_n']}", "kind": kind, "name": name, "art": art, "by": by}
        if code:
            item["code"] = code
        entry["made"].append(item)
    return item


def made_pal(art):
    """A ✏️ Make picture as a one-frame drawing, standing on its bottom row, for run_thing."""
    rows = art["rows"]
    size = max(len(rows), max(len(r) for r in rows))
    left = (size - len(rows[0])) // 2
    grid = ["." * size] * (size - len(rows)) + ["." * left + r + "." * (size - left - len(r)) for r in rows]
    return {"size": size, "palette": art["palette"], "frames": ["".join(grid)]}


MADE_ROW = 100000      # a coded home thing clicked in a home is "placed" thing MADE_ROW + its item number


def made_code(entry, key):
    """The code on a home thing this student drew or was given, or None."""
    item = made_item(entry, key)
    return item.get("code") if item and item["kind"] == "home" else None


def made_code_save(p, data):
    """💻 Saves (or, when empty, takes off) the code on one of this student's home things."""
    entry, code = pixel_entry(p), data.get("code")
    item = made_item(entry, data.get("key"))
    if not item or item["kind"] != "home" or not isinstance(code, str) or len(code) > pixel.MAX_CODE:
        return {"error": "bad"}
    for thing in (item, design_of(entry, item.get("draw"))):      # the next one made from the drawing has the code too
        if thing and code.strip():
            thing["code"] = code
        elif thing:
            thing.pop("code", None)
    home = home_of(entry)
    for room in home_rooms(home):
        for i in room["items"]:
            if i["key"] == item["key"]:
                i.pop("look", None)        # new code starts from the thing as it was drawn
                i["clicks"] = 0
    room_event("home", loc=home["id"])
    pixel_save_soon()
    return {"ok": True}


def made_take(p, spot, key):
    """Takes a thing away from a student: off their pal, out of their hands, out of their home and off their stall."""
    entry = pixel_entry(p)
    item = made_any(entry, key)
    if not item:
        return None
    (entry["mywear"] if item in entry["mywear"] else entry["made"]).remove(item)
    made_put_away(p, spot, item)
    if item.get("sale"):
        market_changed()
    return item


def made_put_away(p, spot, item):
    """Takes a thing off a student's pal, out of their hands and out of their home."""
    entry, key = pixel_entry(p), item["key"]
    if key in entry["wear"].values():
        entry["wear"] = {slot: k for slot, k in entry["wear"].items() if k != key}
        wear_show(spot, entry)
    if entry["holding"] == key:
        entry["holding"] = None
        hold_show(spot, entry)
    if item.get("kind") == "home":
        home = home_of(entry)
        rooms = home_rooms(home)
        if any(i["key"] == key for r in rooms for i in r["items"]):
            for room in rooms:
                room["items"] = [i for i in room["items"] if i["key"] != key]
            room_event("home", loc=home["id"])


def room_make(p, data):
    entry, kind, name = pixel_entry(p), data.get("kind"), data.get("name")
    info = pixel.MADE_KINDS.get(kind) if isinstance(kind, str) else None
    if not info:
        return {"error": "bad"}
    name = pixel.made_name(name)
    if not name:
        return {"error": "Give it a name first! Type one, or tap an idea."}
    if not pixel.made_name_ok(name):
        return {"error": "Please pick a different name. Friends will see it!"}
    art = made_art(data.get("rows"))
    if not art or sum(c != "." for row in art["rows"] for c in row) < 3:
        return {"error": "Draw a bit more first! Click the squares to colour them in."}
    full = made_full(entry, kind)
    if full:
        return {"error": full}
    if entry["coins"] < info["price"]:
        return {"error": f"You need {info['price'] - entry['coins']} more coins. A coding mission pays the most!"}
    entry["coins"] -= info["price"]
    item = made_new(entry, kind, name, art, hang_name(p))
    design_keep(entry, item)
    pixel_save_soon()
    return dict(made_out(entry), ok=True, item=item)


def made_set_name(q, t, name):
    """Gives a made thing (or a kept drawing) a new name, everywhere it shows."""
    entry, t["name"] = pixel_entry(q), name
    design = design_of(entry, t.get("draw"))
    if design:                        # the drawing too, so the next one made from it has the new name
        design["name"] = name
    home = home_of(entry)
    if any(i["key"] == t["key"] for r in home_rooms(home) for i in r["items"]):
        for r in home_rooms(home):
            for i in r["items"]:
                if i["key"] == t["key"]:
                    i["name"] = name
        room_event("home", loc=home["id"])
    if t.get("sale"):
        market_changed()
    pixel_save_soon()


def room_rename(p, data):
    """🏷️ A student renames a thing in their bag, one of their drawings to wear, or a kept drawing."""
    entry = pixel_entry(p)
    t = made_any(entry, data.get("item")) or design_of(entry, data.get("item"))
    if not t or (t.get("kind") or t.get("slot")) not in pixel.MADE_KINDS:
        return {"error": "bad"}
    name = pixel.made_name(data.get("name"))
    if not name:
        return {"error": "Type a name first!"}
    if not pixel.made_name_ok(name):
        return {"error": "Please pick a different name. Friends will see it!"}
    made_set_name(p, t, name)
    return dict(made_out(entry), ok=True)


def room_give(p, spot, data):
    """🎁 Your pal walks over to a friend nearby and hands them something. It's theirs now."""
    room, now, entry = pixel_room, time.time(), pixel_entry(p)
    found = next(((pid, s) for pid, s in room["here"].items() if s["seat"] == data.get("seat")), None)
    if not found or found[1] is spot or found[1]["loc"] != spot["loc"] or not players.get(found[0]):
        return {"error": "Your friend isn't here any more. Pick someone near you!"}
    friend, other = players[found[0]], found[1]
    if abs(other["x"] - spot["x"]) > pixel.GIVE_NEAR:
        return {"error": f"Walk closer to {other['name']} first!"}
    key = data.get("item")
    item = made_any(entry, key)
    if not item:
        return {"error": "bad"}
    theirs, wearing = pixel_entry(friend), item in entry["mywear"]
    if wearing and len(theirs["mywear"]) >= pixel.MY_WEAR_MAX:
        return {"error": f"{other['name']} has lots to wear already! Give them something else."}
    if not wearing and len(theirs["made"]) >= pixel_cap(theirs, "bag")[0]:
        return {"error": f"{other['name']}'s bag is full! Give them something else."}
    if now - spot.get("gave", 0) < pixel.GIVE_GAP and not no_wait(p):
        return {"error": "wait"}
    spot["gave"] = now
    made_take(p, spot, key)
    kind = item["slot"] if wearing else item["kind"]
    gift = made_new(theirs, kind, item["name"], item["art"], item.get("by") or hang_name(p), item.get("code"))
    gift["from"] = hang_name(p)
    # Over to the friend, as for a high five, so everyone sees it handed over.
    spot["x"] = max(8, min(room_width(spot) - 8, other["x"] + (-24 if spot["x"] <= other["x"] else 24)))
    spot["y"], spot["rest"] = other["y"], None
    spot.pop("bite", None)
    room_event("give", seat=spot["seat"], other=other["seat"], x=spot["x"], y=spot["y"],
               art=item["art"], name=item["name"], sort=kind, by=gift["by"], key=gift["key"])
    a = "an" if item["name"][0].lower() in "aeiou" else "a"
    drew = " they drew" if gift["by"] == gift["from"] else ""
    pixel_feed_add(f"🎁 {hang_name(p)} gave {hang_name(friend)} {a} {item['name'].lower()}{drew}!")
    pixel_save_soon()
    return dict(made_out(entry), ok=True)


def room_eat(p, spot, key):
    """😋 A snack is eaten where everyone sees, and then it's gone."""
    item = made_item(pixel_entry(p), key)
    if not item or item["kind"] != "snack":
        return {"error": "bad"}
    made_take(p, spot, key)
    word = random.choice(pixel.SNACK_WORDS)
    if item.get("from"):
        word += f" Thank you, {item['from']}!"
    room_event("eat", seat=spot["seat"], art=item["art"], word=word)
    pixel_save_soon()
    return dict(made_out(pixel_entry(p)), ok=True)


def room_hold(p, spot, key):
    """🧸 The pal carries a toy (or puts it away, with None), and everyone sees it."""
    entry = pixel_entry(p)
    item = made_item(entry, key)
    if key is not None and (not item or item["kind"] != "toy"):
        return {"error": "bad"}
    if item and item.get("sale"):
        return {"error": ON_STALL}
    entry["holding"] = key
    hold_show(spot, entry)
    pixel_save_soon()
    return dict(made_out(entry), ok=True)


# ---- 🎨 Paintings and the 🏛️ Museum ------------------------------------------------------------
# A student paints a picture in the Art studio and keeps it ("paintings", keys "pa:N", numbered
# across the class). They can hang it on a wall at home, and once the class has opened the
# Museum, put it there with a price. Anyone else can buy a copy of it once: the coins go to
# the painter, who keeps the painting. A copy remembers which painting it came from ("of"),
# so the teacher can take a painting down everywhere at once.
def paint_kit(entry=None):
    return {"w": pixel.PAINT_W, "h": pixel.PAINT_H, "sizes": [list(s) for s in pixel.PAINT_SIZES], "colours": list(pixel.PAINT_COLOURS), "inks": pixel.PAINT_INKS,
            "paper": pixel.PAINT_PAPER, "frames": list(pixel.PAINT_FRAMES), "titles": list(pixel.PAINT_TITLES),
            "prices": list(pixel.PAINT_PRICES), "price": pixel.PAINT_PRICE, "max": pixel.PAINT_MAX,
            "bought_max": pixel_cap(entry, "bought")[0] if entry else pixel.PAINT_BOUGHT_MAX, "each": pixel.MUSEUM_EACH, "min": pixel.PAINT_MIN,
            "theme": pixel_class.get("museum_theme", "")}


def museum_theme_of(t):
    """🌟 Whether a painting is marked for this week's Museum theme."""
    theme = pixel_class.get("museum_theme", "")
    return bool(theme) and t.get("theme") == theme


def paint_art_ok(art):
    return (isinstance(art, str) and len(art) in {w * h for w, h in pixel.PAINT_SIZES}
            and set(art) <= set(pixel.PAINT_INKS + "."))


def painting_find(entry, key):
    return next((t for t in entry["paintings"] if t["key"] == key), None) if isinstance(key, str) else None


def painting_by(t):
    """Who painted it, as the class sees them now (🏷️ Hide names counts)."""
    painter = players.get(t.get("painter"))
    return hang_name(painter) if painter else t.get("by", "")


def paintings_out(p):
    """A student's own paintings and the copies they bought, without anyone's ids."""
    out = []
    for t in pixel_entry(p)["paintings"]:
        row = {k: t[k] for k in ("key", "title", "art", "frame")}
        if t.get("of"):
            row.update(copy=True, by=painting_by(t), paid=t.get("paid", 0))
        else:
            row.update(show=bool(t.get("show")), price=t.get("price", pixel.PAINT_PRICE), sold=t.get("sold", 0), theme=museum_theme_of(t))
        out.append(row)
    return out


def museum_works():
    """[(painter, painting)] for every painting in the Museum, the newest put in first."""
    works = [(q, t) for q in players.values() if isinstance(q.get("pixel"), dict)
             for t in q["pixel"].get("paintings") or [] if t.get("show") and not t.get("of")]
    return sorted(works, key=lambda w: -w[1].get("shown_at", 0))


# ---- 🖼️ The class gallery: everyone's pal and every Museum painting, for the projector and for ⭐ votes ----
# Each student has VOTE_STARS stars to give to classmates' drawings (never their own), and can move them.
# Kind by design: nobody sees a count. The projector only marks up to 3 🌟 Class favourites, each with
# at least FAV_MIN stars, and nothing ever says which drawing has fewest.
VOTE_STARS = 3
FAV_MIN = 2
FAV_TOP = 3


def gallery_works():
    works = []
    for q in players.values():
        entry = q.get("pixel")
        if not isinstance(entry, dict) or entry.get("admin") or not entry.get("drawings"):
            continue
        pal = pixel_pal(pixel_entry(q))
        if pal is pixel.PIP:
            continue
        works.append({"id": "pal:" + q["id"], "kind": "pal", "by": hang_name(q), "title": pal.get("title") or "",
                      "pic": pixel_picture_of(pal), "owner": q["id"]})
    for owner, t in museum_works():
        works.append({"id": "art:" + t["key"], "kind": "art", "by": hang_name(owner), "title": t["title"],
                      "art": t["art"], "frame": t["frame"], "owner": owner["id"], "theme": museum_theme_of(t)})
    return works


def gallery_votes():
    return pixel_class.setdefault("votes", {})


def gallery_favs(works):
    """The ids of up to FAV_TOP class favourites. Counts stay on the server."""
    here = {w["id"] for w in works}
    count = {}
    for picks in gallery_votes().values():
        for wid in picks:
            if wid in here:
                count[wid] = count.get(wid, 0) + 1
    top = sorted((wid for wid, n in count.items() if n >= FAV_MIN), key=lambda wid: -count[wid])[:FAV_TOP]
    return set(top)


def gallery_view(p=None):
    works = gallery_works()
    favs = gallery_favs(works)
    mine = [wid for wid in gallery_votes().get(p["id"], []) if any(w["id"] == wid for w in works)] if p else []
    out = []
    for w in works:
        row = {k: v for k, v in w.items() if k != "owner"}
        row["fav"] = w["id"] in favs
        if p:
            row["mine"] = w["owner"] == p["id"]
            row["starred"] = w["id"] in mine
        out.append(row)
    out.sort(key=lambda w: not w.get("theme"))         # 🌟 the week's theme first: the projector's Opening day
    view = {"works": out, "paint": paint_kit(), "theme": pixel_class.get("museum_theme", "")}
    if p:
        view["left"] = VOTE_STARS - len(mine)
        view["stars"] = VOTE_STARS
    return view


def gallery_vote(p, wid, on):
    works = {w["id"]: w for w in gallery_works()}
    w = works.get(wid)
    if not w:
        return {"error": "That drawing isn't in the gallery any more."}
    if w["owner"] == p["id"]:
        return {"error": "Give your stars to a friend's drawing."}
    votes = gallery_votes()
    before = gallery_favs(list(works.values()))
    picks = [x for x in votes.get(p["id"], []) if x in works and x != wid]
    if on:
        if len(picks) >= VOTE_STARS:
            return {"error": f"You gave all {VOTE_STARS} stars. Tap a ⭐ again to take one back."}
        picks.append(wid)
    votes[p["id"]] = picks
    if museum_open() and gallery_favs(list(works.values())) != before:
        room_event("museum", loc=0, wall=museum_wall())       # 🌟 a painting's rosette comes or goes
    pixel_save_soon()
    return {"ok": True, "left": VOTE_STARS - len(picks)}


def museum_public(owner, t, p=None):
    return {"key": t["key"], "title": t["title"], "art": t["art"], "frame": t["frame"], "price": t["price"],
            "sold": t.get("sold", 0), "by": hang_name(owner), "mine": owner is p,
            "have": bool(p) and p["id"] in t.get("buyers", [])}


def museum_wall():
    """The frames on the Museum's wall: the newest painting of each painter, newest first.
    🌟 "fav" marks a class favourite from the gallery's ⭐ votes (no counts)."""
    wall, seen, favs = [], set(), gallery_favs(gallery_works())
    works = museum_works()                     # 🌟 a theme painting goes up first, in place of its painter's newest
    for owner, t in [w for w in works if museum_theme_of(w[1])] + [w for w in works if not museum_theme_of(w[1])]:
        if owner["id"] in seen:
            continue
        seen.add(owner["id"])
        wall.append({"key": t["key"], "title": t["title"], "art": t["art"], "frame": t["frame"], "by": hang_name(owner), "price": t["price"],
                     "fav": "art:" + t["key"] in favs, "theme": museum_theme_of(t)})
        if len(wall) >= pixel.MUSEUM_WALL:
            break
    return wall


def museum_changed():
    if museum_open():
        room_event("museum", loc=0, wall=museum_wall())


def painting_unhang(p, key):
    """Takes a painting off the walls of this student's home."""
    home = home_of(pixel_entry(p))
    rooms = home_rooms(home)
    if any(i["key"] == key for r in rooms for i in r["items"]):
        for room in rooms:
            room["items"] = [i for i in room["items"] if i["key"] != key]
        room_event("home", loc=home["id"])


def painting_rehang(p, t):
    """A painting changed: the copy of it on this student's wall changes too."""
    home = home_of(pixel_entry(p))
    hung = [i for r in home_rooms(home) for i in r["items"] if i["key"] == t["key"]]
    for item in hung:
        item.update(name=t["title"], pic={"art": t["art"], "frame": t["frame"]})
    if hung:
        room_event("home", loc=home["id"])


def paint_title(raw):
    """(title, error) for a title a painter typed or tapped."""
    title = pixel.made_name(raw)
    if not title:
        return None, "Give your painting a name first! Type one, or tap 🎲."
    if not pixel.made_name_ok(title):
        return None, "Please pick a different name. Friends will see it!"
    return title, None


def paint_save(p, data):
    entry, art, frame = pixel_entry(p), data.get("art"), data.get("frame")
    if not paint_art_ok(art) or type(frame) is not int or not 0 <= frame < len(pixel.PAINT_FRAMES):
        return {"error": "bad"}
    title, wrong = paint_title(data.get("title"))
    if wrong:
        return {"error": wrong}
    if sum(c != "." for c in art) < pixel.PAINT_MIN:
        return {"error": "Paint a bit more first! Colour in some more squares."}
    key = data.get("key")
    if key is not None:         # ✏️ painting more on one of their own
        t = painting_find(entry, key)
        if not t or t.get("of"):
            return {"error": "bad"}
        t.update(art=art, title=title, frame=frame)
        painting_rehang(p, t)
        if t.get("show"):
            museum_changed()
    else:
        if sum(1 for t in entry["paintings"] if not t.get("of")) >= pixel.PAINT_MAX:
            return {"error": f"You have {pixel.PAINT_MAX} paintings already! Throw one away in 🖼️ My paintings to paint a new one."}
        pixel_class["paint_n"] = pixel_class.get("paint_n", 0) + 1
        t = {"key": f"pa:{pixel_class['paint_n']}", "title": title, "art": art, "frame": frame,
             "price": pixel.PAINT_PRICE, "show": False, "sold": 0, "buyers": [], "made": pixel_day_name()}
        entry["paintings"].append(t)
        pixel_feed_add(f"🎨 {hang_name(p)} painted “{title}”!")
    pixel_save_soon()
    return {"ok": True, "key": t["key"], "paintings": paintings_out(p)}


def paint_rename(p, data):
    """A new name for one of a painter's own paintings, at home and in the Museum too."""
    t = painting_find(pixel_entry(p), data.get("key"))
    if not t or t.get("of"):
        return {"error": "bad"}
    title, wrong = paint_title(data.get("title"))
    if wrong:
        return {"error": wrong}
    t["title"] = title
    painting_rehang(p, t)
    if t.get("show"):
        museum_changed()
    pixel_save_soon()
    return {"ok": True, "paintings": paintings_out(p)}


def paint_show(p, data):
    entry, price = pixel_entry(p), data.get("price")
    t = painting_find(entry, data.get("key"))
    if not t or t.get("of") or type(price) is not int or price not in pixel.PAINT_PRICES:
        return {"error": "bad"}
    if not museum_open():
        return {"error": "The Museum isn't open yet! It opens at the next 🎉 class party."}
    if not t.get("show"):
        if sum(1 for x in entry["paintings"] if x.get("show") and not x.get("of")) >= pixel.MUSEUM_EACH:
            return {"error": f"You have {pixel.MUSEUM_EACH} paintings in the Museum already! Take one out first."}
        t["show"], t["shown_at"] = True, time.time()
        pixel_feed_add(f"🏛️ {hang_name(p)} put “{t['title']}” in the Museum!")
    t["price"] = price
    museum_changed()
    pixel_save_soon()
    return {"ok": True, "paintings": paintings_out(p)}


def paint_unshow(p, data):
    t = painting_find(pixel_entry(p), data.get("key"))
    if not t or t.get("of"):
        return {"error": "bad"}
    if t.get("show"):
        t["show"] = False
        museum_changed()
        pixel_save_soon()
    return {"ok": True, "paintings": paintings_out(p)}


def paint_bin(p, data):
    entry = pixel_entry(p)
    t = painting_find(entry, data.get("key"))
    if not t:
        return {"error": "bad"}
    entry["paintings"].remove(t)
    painting_unhang(p, t["key"])
    if t.get("show"):
        museum_changed()
    pixel_save_soon()
    return {"ok": True, "paintings": paintings_out(p)}


def paint_buy(p, spot, data):
    if not museum_open():
        return {"error": "The Museum isn't open yet! It opens at the next 🎉 class party."}
    key, entry = data.get("key"), pixel_entry(p)
    owner, t = next(((q, x) for q, x in museum_works() if x["key"] == key), (None, None))
    if not t:
        return {"error": "That painting isn't in the Museum any more."}
    if owner is p:
        return {"error": "That's your own painting! Hang it up from 🖼️ My paintings."}
    if p["id"] in t["buyers"]:
        return {"error": "You have a copy of this one already! Look in 🖼️ My paintings."}
    most, more = pixel_cap(entry, "bought")
    if sum(1 for x in entry["paintings"] if x.get("of")) >= most:
        return {"error": f"You have {most} paintings from the Museum already! Throw one away to buy another. {more}"}
    if entry["coins"] < t["price"]:
        return {"error": f"You need {t['price'] - entry['coins']} more coins. A coding mission pays the most!"}
    entry["coins"] -= t["price"]
    pixel_pay(owner, t["price"], play=False)      # all of it goes to the painter, and it isn't play coins
    t["sold"] = t.get("sold", 0) + 1
    t["buyers"].append(p["id"])
    pixel_class["paint_n"] = pixel_class.get("paint_n", 0) + 1
    copy = {"key": f"pa:{pixel_class['paint_n']}", "title": t["title"], "art": t["art"], "frame": t["frame"],
            "of": t["key"], "painter": owner["id"], "by": owner["name"], "paid": t["price"]}
    entry["paintings"].append(copy)
    theirs = pixel_entry(owner)
    theirs["paint_news"] = (theirs["paint_news"] + [{"who": hang_name(p), "title": t["title"], "coins": t["price"]}])[-pixel.PAINT_NEWS_MAX:]
    sale_note(owner, t["title"], t["price"], hang_name(p), "museum")
    pixel_badge(owner, "gallery")
    pixel_feed_add(f"🏛️ {hang_name(p)} bought a copy of {hang_name(owner)}'s “{t['title']}”!")
    if spot:
        room_event("fx", seat=spot["seat"], name="hearts", x=spot["x"])
    painter_spot = pixel_room["here"].get(owner["id"])
    if painter_spot:            # wakes the painter's screen, wherever they are, for the good news
        room_event("sold", loc=painter_spot["loc"], seat=painter_spot["seat"])
    museum_changed()            # the price tag's sold count
    pixel_save_soon()
    return {"ok": True, "coins": entry["coins"], "key": copy["key"], "paintings": paintings_out(p)}


def room_paint(p, spot, data):
    action = data.get("action")
    if action == "save":
        return paint_save(p, data)
    if action == "show":
        return paint_show(p, data)
    if action == "rename":
        return paint_rename(p, data)
    if action == "unshow":
        return paint_unshow(p, data)
    if action == "theme":              # 🌟 mark one of my Museum paintings for this week's theme (one each), or unmark it
        entry, theme = pixel_entry(p), pixel_class.get("museum_theme", "")
        t = painting_find(entry, data.get("key"))
        if not theme:
            return {"error": "There's no Museum theme this week."}
        if not t or t.get("of") or not t.get("show"):
            return {"error": "Put it in the Museum first."}
        on = not museum_theme_of(t)
        for x in entry["paintings"]:
            x.pop("theme", None)
        if on:
            t["theme"] = theme
        museum_changed()
        pixel_save_soon()
        return {"ok": True, "paintings": paintings_out(p)}
    if action == "bin":
        return paint_bin(p, data)
    if action == "buy":
        return paint_buy(p, spot, data)
    if action == "list":
        return {"ok": True, "open": museum_open(), "works": [museum_public(q, t, p) for q, t in museum_works()]}
    if action == "seen":
        pixel_entry(p)["paint_news"] = []
        pixel_save_soon()
        return {"ok": True, "paintings": paintings_out(p)}
    return {"error": "bad"}


def museum_teacher_list():
    """Every painting in the Museum, with real names, for the teacher."""
    return [dict(museum_public(q, t), by=q["name"]) for q, t in museum_works()]


def museum_remove(key):
    """The teacher takes a painting down: out of the Museum, and every copy of it too."""
    gone = False
    for q in list(players.values()):
        entry = q.get("pixel")
        if not isinstance(entry, dict):
            continue
        for t in [t for t in entry.get("paintings") or [] if t["key"] == key or t.get("of") == key]:
            entry["paintings"].remove(t)
            painting_unhang(q, t["key"])
            gone = True
    if gone:
        museum_changed()
        pixel_save_soon()
    return gone


# ---- 🛒 The Market ---------------------------------------------------------------------------------
# A student puts things from ✏️ Make on their stall with a price ("sale": its id, numbered across
# the class, the price, and when it went out). Anyone else at the Market can buy one: the thing
# itself moves to the buyer's bag, and the coins go to the seller.
ON_STALL = "It's on your 🛒 stall! Take it back first."


def sale_note(owner, what, coins, to, where):
    """📒 One line in a seller's sales book."""
    sales = pixel_entry(owner).setdefault("sales", [])
    sales.append({"day": pixel_day_name(), "what": what, "coins": coins, "to": to, "where": where})
    del sales[:-pixel.SALES_MAX]


def sold_today(entry, where="market"):
    today = pixel_day_name()
    return any(s["day"] == today and s["where"] == where for s in entry.get("sales", []))


def market_items():
    """[(seller, thing)] for everything on a stall."""
    return [(q, t) for q in players.values() if isinstance(q.get("pixel"), dict)
            for t in (q["pixel"].get("made") or []) + (q["pixel"].get("mywear") or []) if t.get("sale")]


def market_public(t):
    return {"id": t["sale"]["id"], "name": t["name"], "kind": t.get("kind") or t.get("slot"), "art": t["art"],
            "price": t["sale"]["price"], "drew": t.get("by", ""), "coded": bool(t.get("code"))}


def market_stalls(p=None):
    """Every stall with something on it, the one with the newest thing first."""
    stalls = {}
    for q, t in market_items():
        stalls.setdefault(q["id"], (q, []))[1].append(t)
    out = []
    for q, things in sorted(stalls.values(), key=lambda s: -max(t["sale"]["at"] for t in s[1])):
        things.sort(key=lambda t: t["sale"]["at"])
        out.append({"by": hang_name(q), "mine": q is p, "things": [market_public(t) for t in things]})
    return out


# 🏪 A student claims a stall by clicking a free one in the Hang out (one each). It stays theirs
# while they have things on it or are in the Hang out; after that it shows as free again.
def stall_claims():
    claims = pixel_class.setdefault("stalls", [None] * pixel.MARKET_STALLS)
    claims += [None] * (pixel.MARKET_STALLS - len(claims))
    return claims


def stall_owner(i):
    """The player whose stall this is, or None when it's free."""
    q = players.get(stall_claims()[i] or "")
    if q and (q["id"] in pixel_room["here"] or any(o is q for o, _ in market_items())):
        return q
    return None


def stall_of(p):
    """The slot of p's stall, or None."""
    return next((i for i, pid in enumerate(stall_claims()) if pid == p["id"] and stall_owner(i)), None)


def stall_claim(p, slot):
    """Makes a free stall p's own. A stall p had before is let go."""
    if type(slot) is not int or not 0 <= slot < pixel.MARKET_STALLS:
        return {"error": "bad"}
    owner = stall_owner(slot)
    if owner and owner is not p:
        return {"error": f"That's {hang_name(owner)}'s stall! Find one that says Free stall."}
    claims = stall_claims()
    for i, pid in enumerate(claims):
        if pid == p["id"]:
            claims[i] = None
    claims[slot] = p["id"]
    market_changed()
    pixel_save_soon()
    return {"ok": True, "stalls": market_stalls(p), "stall": slot}


def stall_look(entry):
    """🏪 How this student's stall looks: {"awning": index or None, "deco": key, "sign": text}."""
    look = entry.get("stall_look") or {}
    awning = look.get("awning")
    return {"awning": awning if type(awning) is int and 0 <= awning < len(pixel.STALL_AWNINGS) else None,
            "deco": look.get("deco") if look.get("deco") in pixel.STALL_DECOS else "none",
            "sign": look.get("sign") or ""}


def stall_style(p, data):
    """Changes one part of how p's stall looks: the awning, the decoration or the sign."""
    entry = pixel_entry(p)
    look = dict(stall_look(entry))
    if "awning" in data:
        awning = data["awning"]
        if type(awning) is not int or not 0 <= awning < len(pixel.STALL_AWNINGS):
            return {"error": "bad"}
        look["awning"] = awning
    if "deco" in data:
        if data["deco"] not in pixel.STALL_DECOS:
            return {"error": "bad"}
        need = pixel.STALL_DECO_DOORS.get(data["deco"], 0)
        if len(entry.get("doors", [])) < need:
            return {"error": f"Open {need} doors of the ❄️ winter calendar to get this one!"}
        look["deco"] = data["deco"]
    if "sign" in data:
        sign = pixel.made_name(data["sign"])[:pixel.STALL_SIGN_MAX].strip()
        if sign and not pixel.made_name_ok(sign):
            return {"error": "Please pick different words. Everyone will see your sign!"}
        look["sign"] = sign
    entry["stall_look"] = look
    market_changed()
    pixel_save_soon()
    return {"ok": True, "look": look, "stalls": market_stalls(p), "stall": stall_of(p)}


def market_world():
    """The stalls standing in the Market in the Hang out, for every screen: None for a free one."""
    out = []
    for i in range(pixel.MARKET_STALLS):
        q = stall_owner(i)
        out.append(q and {"by": hang_name(q), "look": stall_look(pixel_entry(q)), "sold_today": sold_today(pixel_entry(q)),
                          "things": [market_public(t) for t in sorted((t for o, t in market_items() if o is q), key=lambda t: t["sale"]["at"])]})
    return out


def market_changed():
    room_event("market", loc=0, stalls=market_world())


def in_market(spot):
    places, i = hang_places(), int(spot["x"] // pixel.PLACE_W)
    return not spot["loc"] and 0 <= i < len(places) and places[i] in pixel.MARKET_PLACES


def market_sell(p, spot, data):
    """Puts a thing on the stall, or changes its price."""
    entry, price = pixel_entry(p), data.get("price")
    item = made_any(entry, data.get("item"))
    if not item or type(price) is not int or not pixel.MARKET_MIN <= price <= pixel.MARKET_MAX:
        return {"error": "bad"}
    if item.get("sale"):
        item["sale"]["price"] = price
    else:
        if sum(1 for t in entry["made"] + entry["mywear"] if t.get("sale")) >= pixel.MARKET_EACH:
            return {"error": f"Your stall has {pixel.MARKET_EACH} things on it already! Wait for one to sell, or take one back."}
        if stall_of(p) is None:       # selling from 🎒 My things without a stall: the first free one
            free = next((i for i in range(pixel.MARKET_STALLS) if not stall_owner(i)), None)
            if free is not None:
                stall_claims()[free] = p["id"]
        made_put_away(p, spot, item)
        pixel_class["sale_n"] = pixel_class.get("sale_n", 0) + 1
        item["sale"] = {"id": f"sl:{pixel_class['sale_n']}", "price": price, "at": time.time()}
        a = "an" if item["name"][0].lower() in "aeiou" else "a"
        pixel_feed_add(f"🛒 {hang_name(p)} is selling {a} {item['name'].lower()} on Market Street!")
    market_changed()
    pixel_save_soon()
    return dict(made_out(entry), ok=True, stall=stall_of(p))


def market_unsell(p, data):
    entry = pixel_entry(p)
    item = made_any(entry, data.get("item"))
    if not item:
        return {"error": "bad"}
    if item.pop("sale", None):
        market_changed()
        pixel_save_soon()
    return dict(made_out(entry), ok=True)


def market_buy(p, spot, data):
    entry = pixel_entry(p)
    owner, t = next(((q, x) for q, x in market_items() if x["sale"]["id"] == data.get("sale")), (None, None))
    if not t:
        return {"error": "Someone else bought that one, or it's not for sale any more."}
    if owner is p:
        return {"error": "That's on your own stall!"}
    if not spot or not in_market(spot):
        return {"error": "Walk to 🛍️ Market Street to buy it!"}
    kind = t.get("kind") or t["slot"]
    if kind in pixel.MY_WEAR_SLOTS and len(entry["mywear"]) >= pixel.MY_WEAR_MAX:
        return {"error": f"You have {pixel.MY_WEAR_MAX} things to wear already! Give one away, or throw one away in ✏️ Make."}
    most, more = pixel_cap(entry, "bag")
    if kind not in pixel.MY_WEAR_SLOTS and len(entry["made"]) >= most:
        return {"error": f"Your bag is full! It holds {most} things. Give one away, or eat a snack. {more}"}
    price = t["sale"]["price"]
    if entry["coins"] < price:
        return {"error": f"You need {price - entry['coins']} more coins. A coding mission pays the most!"}
    entry["coins"] -= price
    pixel_pay(owner, price, play=False)      # all of it goes to the seller, and it isn't play coins
    owner_spot = pixel_room["here"].get(owner["id"])
    made_take(owner, owner_spot, t["key"])
    got = made_new(entry, kind, t["name"], t["art"], t.get("by") or hang_name(owner), t.get("code"))     # its code comes too, like a gift
    got["shop"] = hang_name(owner)
    theirs = pixel_entry(owner)
    theirs["market_news"] = (theirs["market_news"] + [{"who": hang_name(p), "name": t["name"], "coins": price}])[-pixel.MARKET_NEWS_MAX:]
    sale_note(owner, t["name"], price, hang_name(p), "market")
    pixel_feed_add(f"🛒 {hang_name(p)} bought {hang_name(owner)}'s {t['name'].lower()}!")
    room_event("fx", seat=spot["seat"], name="hearts", x=spot["x"])
    if owner_spot:              # wakes the seller's screen, wherever they are, for the good news
        room_event("sold", loc=owner_spot["loc"], seat=owner_spot["seat"])
    pixel_save_soon()
    return dict(made_out(entry), ok=True, item=got)


def room_market(p, spot, data):
    action = data.get("action")
    if action == "list":
        return {"ok": True, "stalls": market_stalls(p), "stall": stall_of(p), "look": stall_look(pixel_entry(p))}
    if action == "style":              # 🏪 how my stall looks
        return stall_style(p, data)
    if action == "claim":
        return stall_claim(p, data.get("slot"))
    if action == "sell":
        return market_sell(p, spot, data)
    if action == "unsell":
        return market_unsell(p, data)
    if action == "buy":
        return market_buy(p, spot, data)
    if action == "seen":
        pixel_entry(p)["market_news"] = []
        pixel_save_soon()
        return dict(made_out(pixel_entry(p)), ok=True)
    return {"error": "bad"}


# ---- 🐾 Pets ---------------------------------------------------------------------------------------
def class_pets_view():
    """For the class screen: how many pets the class has, and the most loved one."""
    pets = [(q, pet) for q in players.values() if isinstance(q.get("pixel"), dict) for pet in q["pixel"].get("pets") or []]
    if not pets:
        return None
    q, best = max(pets, key=lambda qp: qp[1].get("love", 0))
    top = {"name": best["name"], "kind": pixel.PETS.get(best["kind"], {}).get("name", ""), "owner": hang_name(q),
           "love": best.get("love", 0)} if best.get("love", 0) > 0 else None
    return {"count": len(pets), "kinds": len({pet["kind"] for _, pet in pets}), "top": top}


def pet_row(entry):
    """The pet out with a student in the Hang out, as every screen draws it, or None."""
    i = entry["pet_out"]
    if not 0 <= i < len(entry["pets"]):
        return None
    pet = pet_public(entry["pets"][i])
    return dict(pet, ride=True) if entry["pet_ride"] and pet["stage"] >= pixel_magic.PET_RIDE else pet


def pet_public(pet):
    return {"kind": pet["kind"], "name": pet["name"], "dress": pet_dress(pet), "hat": pet.get("hat"), "shiny": bool(pet.get("shiny")),
            "collar": pet.get("collar"), "stage": pixel_magic.pet_stage(pet.get("grown", 0))}


def pet_berries(entry):
    """🍓 Grow berries left to feed. Counted from what's been coded, so it can't be got any other way."""
    keys = pixel.LEVEL_BY_KEY
    won = sum((entry["solved"].get(k) or [False])[0] for k in keys) + sum(k in keys for k in entry["remixed"] + entry["fixed"])
    return max(0, won - entry["berries_used"])


def pet_feed(p, spot, i):
    """🍓 One grow berry for one pet, from the Hang out or straight from Code."""
    entry = pixel_entry(p)
    if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(entry["pets"]):
        return {"error": "bad"}
    pet = entry["pets"][i]
    was = pet.get("grown", 0)
    if was >= pixel_magic.PET_FULL:
        return {"error": f"{pet['name']} is all grown up! Feed a different pet."}
    if not pet_berries(entry):
        return {"error": "No grow berries left. Every mission, Your turn and Fix it gives you one!"}
    entry["berries_used"] += 1
    pet["grown"] = was + 1
    stage = pixel_magic.pet_stage(was + 1)
    grew = stage > pixel_magic.pet_stage(was)
    if spot and i == entry["pet_out"]:
        spot["pet"] = pet_row(entry)
        room_event("petgrow", seat=spot["seat"], pet=spot["pet"], grew=grew, word=pixel_magic.PET_GROW[stage][1])
    if grew and stage >= pixel_magic.PET_RIDE:
        word = pixel_magic.PET_GROW[stage][1]
        pixel_feed_add(f"🍓 {hang_name(p)}'s {pet['name']} grew into a {word}!")
        if stage == len(pixel_magic.PET_GROW) - 1:
            room_event("learned", what="pet", about=pet["name"], by=hang_name(p))
    pixel_save_soon()
    return dict(pets_view(entry), ok=True, pet=i, grew=grew, stage=stage)


def pet_dress(pet):
    """What a pet's love has won it: [] up to ["bow", "sparkle", "crown"]."""
    return [key for need, key, _ in pixel.PET_LOVE_STEPS if pet.get("love", 0) >= need]


def pet_love(owner_p, spot, i, amount):
    """Adds love to a student's pet, up to the day's limit. A new step is news for everyone there."""
    entry = pixel_entry(owner_p)
    if not 0 <= i < len(entry["pets"]):
        return 0
    pet, today = entry["pets"][i], pixel_day_name()
    day = pet.get("love_day") or ["", 0]
    if day[0] != today:
        day = [today, 0]
    amount = max(0, min(amount, pixel.PET_LOVE_DAY - day[1]))
    if not amount:
        return 0
    before = pet_dress(pet)
    pet["love"], pet["love_day"] = pet.get("love", 0) + amount, [today, day[1] + amount]
    won = [k for k in pet_dress(pet) if k not in before]
    if "crown" in won:
        pixel_badge(owner_p, "petcrown")
    if won and spot:
        spot["pet"] = pet_row(entry)
        room_event("pet", seat=spot["seat"], pet=spot["pet"])
        words = next(w for _, k, w in pixel.PET_LOVE_STEPS if k == won[-1])
        room_event("float", seat=spot["seat"], text=f"💕 {pet['name']} won {words}!", combo=True)
        pixel_feed_add(f"💕 {hang_name(owner_p)}'s {pet['name']} won {words}!")
    pixel_save_soon()
    return amount


def pets_view(entry):
    return {"pets": entry["pets"], "out": entry["pet_out"], "eggs": entry["eggs"], "coins": entry["coins"], "today": pixel_day_name(),
            "collars": entry["collars"], "berries": pet_berries(entry), "riding": entry["pet_ride"]}


def pet_hatch(entry, egg):
    """Which pet an egg gives: one you don't have yet if there is one, then any of them."""
    pool = [k for k, pet in pixel.PETS.items() if pet["egg"] == egg]
    have = {pet["kind"] for pet in entry["pets"]}
    return random.choice([k for k in pool if k not in have] or pool)


def room_pet(p, spot, data):
    entry, do = pixel_entry(p), data.get("do")
    seat = spot["seat"]

    def show_pet():
        spot["pet"] = pet_row(entry)
        room_event("pet", seat=seat, pet=spot["pet"])

    if do == "buy":
        egg = data.get("egg")
        if not isinstance(egg, str) or egg not in pixel.EGGS:
            return {"error": "bad"}
        if pixel.EGGS[egg].get("season") == "winter" and not winter():
            return {"error": "❄️ The snow egg comes back when the Snow Village opens!"}
        if len(entry["eggs"]) >= pixel.EGG_MAX:
            return {"error": "Hatch an egg you have first!"}
        if len(entry["pets"]) + len(entry["eggs"]) >= pixel.PET_MAX:
            return {"error": "You have lots of pets already!"}
        price = pixel.EGGS[egg]["price"]
        if entry["coins"] < price:
            return {"error": f"You need {price - entry['coins']} more coins. A coding mission pays the most!"}
        entry["coins"] -= price
        entry["eggs"].append({"egg": egg, "warm": 0})
        if pixel.EGGS[egg].get("legend"):
            legend_feed(p, pixel.EGGS[egg]["name"])
        pixel_save_soon()
        return dict(pets_view(entry), ok=True)
    if do == "warm":
        i = data.get("egg")
        if not isinstance(i, int) or not 0 <= i < len(entry["eggs"]):
            return {"error": "bad"}
        if len(entry["pets"]) >= pixel.PET_MAX:
            return {"error": "You have lots of pets already!"}
        egg = entry["eggs"][i]
        egg["warm"] += 1
        hatched = None
        if egg["warm"] >= pixel.PET_WARM:
            entry["eggs"].pop(i)
            kind = pet_hatch(entry, egg["egg"])
            new = kind not in {pet["kind"] for pet in entry["pets"]}
            hatched = {"kind": kind, "name": pixel.PETS[kind]["name"]}
            shiny = random.randrange(pixel.SHINY_ODDS) == 0
            entry["pets"].append(dict(hatched, shiny=True) if shiny else dict(hatched))
            entry["pet_out"] = len(entry["pets"]) - 1        # a new pet comes straight out with you
            show_pet()
            more = {"moment": "shiny"} if shiny else {}       # a shiny reaches the class screen even from a home
            room_event("hatched", seat=seat, pet=kind, shiny=shiny, pet_name=pixel.PETS[kind]["name"], **more)
            day = pixel_day()
            day["hatched"] = day.get("hatched", 0) + 1
            if shiny and not day.get("first_shiny"):
                day["first_shiny"] = {"pid": p["id"], "name": pixel.PETS[kind]["name"]}
            if shiny:
                pixel_feed_add(f"✨ {hang_name(p)} hatched a SHINY {pixel.PETS[kind]['name'].lower()}!")
            elif new:
                pixel_feed_add(f"🐣 {hang_name(p)} hatched a {pixel.PETS[kind]['name'].lower()}!")
            hatched["new"], hatched["shiny"] = new, shiny
            earned = []
            pixel_badge(p, "hatch", earned)
            if shiny:
                pixel_badge(p, "shiny", earned)
            if len({pet["kind"] for pet in entry["pets"]}) == len(pixel.PETS):
                pixel_badge(p, "petbook", earned)
            hatched["badges"] = earned
        pixel_save_soon()
        return dict(pets_view(entry), ok=True, hatched=hatched, warm=egg["warm"])
    if do == "out":
        i = data.get("pet")
        if i is not None and (not isinstance(i, int) or not 0 <= i < len(entry["pets"])):
            return {"error": "bad"}
        entry["pet_out"] = -1 if i is None or i == entry["pet_out"] else i
        show_pet()
        pixel_save_soon()
        return dict(pets_view(entry), ok=True)
    if do == "feed":
        return pet_feed(p, spot, data.get("pet"))
    if do == "ride":      # 🐾 get on the pet that's out, or off it
        pet = pet_row(entry)
        if not pet or pet["stage"] < pixel_magic.PET_RIDE:
            return {"error": f"Grow it into a {pixel_magic.PET_GROW[pixel_magic.PET_RIDE][1]} first, then you can ride it!"}
        entry["pet_ride"] = not entry["pet_ride"]
        show_pet()
        pixel_save_soon()
        return dict(pets_view(entry), ok=True)
    if do == "name":
        i, name = data.get("pet"), data.get("name")
        if not isinstance(i, int) or not 0 <= i < len(entry["pets"]) or not isinstance(name, str):
            return {"error": "bad"}
        kind = entry["pets"][i]["kind"]
        if name not in pixel.PET_NAMES and name != pixel.PETS[kind]["name"]:
            return {"error": "bad"}
        entry["pets"][i]["name"] = name
        if i == entry["pet_out"]:
            show_pet()
        pixel_save_soon()
        return dict(pets_view(entry), ok=True)
    if do == "pat":
        other = next((s for s in pixel_room["here"].values() if s["seat"] == data.get("seat")), None)
        if not other or not other.get("pet") or other["loc"] != spot["loc"]:
            return {"error": "bad"}
        now = time.time()
        if now - spot.get("patted", 0) < pixel.PAT_GAP and not no_wait(p):
            return {"error": "wait"}
        spot["patted"] = now
        room_event("patted", loc=spot["loc"], seat=other["seat"], by=seat)
        owner = next((players.get(pid) for pid, s in pixel_room["here"].items() if s is other), None)
        if owner:
            pet_love(owner, other, pixel_entry(owner)["pet_out"], 1)
            mine = pixel_entry(owner)["pets"][pixel_entry(owner)["pet_out"]] if 0 <= pixel_entry(owner)["pet_out"] < len(pixel_entry(owner)["pets"]) else {}
            if mine.get("routine") and now - other.get("petshow_at", 0) >= pixel_petschool.PAT_SHOW_GAP:     # 🎓 a pat shows off its coded routine
                other["petshow_at"] = now
                room_event("petshow", seat=other["seat"], names=mine["routine"], by=seat)
            if owner is not p:
                day_job(p, "pat", who=owner["id"])
                kid = pixel_day_kid(p)
                kid["pats"] = kid.get("pats", 0) + 1
        return {"ok": True}
    if do == "snack":
        item = made_item(entry, data.get("item"))
        if not spot.get("pet") or not item or item["kind"] != "snack":
            return {"error": "bad"}
        made_take(p, spot, item["key"])
        room_event("pettrick", seat=seat, name="love")
        room_event("float", seat=seat, text=f"😋 {random.choice(pixel.SNACK_WORDS)}")
        pet_love(p, spot, entry["pet_out"], pixel.PET_SNACK_LOVE)
        return dict(pets_view(entry), **made_out(entry), ok=True)
    if do == "collar":    # 🎀 buy a collar the first time, then put it on (or None to take it off)
        i, key = data.get("pet"), data.get("collar")
        if not isinstance(i, int) or not 0 <= i < len(entry["pets"]) or (key is not None and (not isinstance(key, str) or key not in pixel.PET_COLLARS)):
            return {"error": "bad"}
        if key and key not in entry["collars"]:
            price = pixel.PET_COLLARS[key]["price"]
            if entry["coins"] < price:
                return {"error": f"You need {price - entry['coins']} more coins. A coding mission pays the most!"}
            entry["coins"] -= price
            entry["collars"].append(key)
            if pixel.PET_COLLARS[key].get("legend"):
                legend_feed(p, pixel.PET_COLLARS[key]["name"])
        entry["pets"][i]["collar"] = key
        if i == entry["pet_out"]:
            show_pet()
        pixel_save_soon()
        return dict(pets_view(entry), ok=True)
    if do == "hat":       # 🎩 a pet can wear any hat its owner has (not drawn ones)
        i, hat = data.get("pet"), data.get("hat")
        if not isinstance(i, int) or not 0 <= i < len(entry["pets"]):
            return {"error": "bad"}
        if hat is not None and not (isinstance(hat, str) and (pixel.GIFTS.get(hat) or {}).get("slot") == "hat" and hat in pixel_owned(entry)):
            return {"error": "bad"}
        entry["pets"][i]["hat"] = hat
        if i == entry["pet_out"]:
            show_pet()
        pixel_save_soon()
        return dict(pets_view(entry), ok=True)
    if do == "trick":
        name, now = data.get("name"), time.time()
        if not isinstance(name, str) or name not in pixel.PET_TRICKS or not spot.get("pet"):
            return {"error": "bad"}
        if now - spot.get("tricked", 0) < pixel.PAT_GAP and not no_wait(p):
            return {"error": "wait"}
        spot["tricked"] = now
        at = data.get("at")          # 🐾 the Pet Park's hoop: the pet runs over and jumps through it
        deep = data.get("deep")
        if isinstance(at, (int, float)) and not isinstance(at, bool) and name == "hop" and 0 <= at <= room_width(spot):
            deep = deep if isinstance(deep, (int, float)) and not isinstance(deep, bool) and 0 <= deep <= 1 else None
            room_event("pettrick", seat=seat, name=name, at=round(at), deep=deep)
            day_job(p, "hoop")
        else:
            room_event("pettrick", seat=seat, name=name)
        pet_love(p, spot, entry["pet_out"], 1)
        return dict(pets_view(entry), ok=True)
    if do == "list":
        party_eggs_sync(entry)
        return dict(pets_view(entry), ok=True)
    if do == "school":
        return pet_school(p, spot, data)
    return {"error": "bad"}


def pet_school(p, spot, data):
    """🎓 Pet school: open the code box for the pet that's out (no code), or run a routine for it."""
    entry, code, now = pixel_entry(p), data.get("code"), time.time()
    i = entry["pet_out"]
    if not 0 <= i < len(entry["pets"]) or not spot.get("pet"):
        return {"error": "Take a pet out with you first, then teach it."}
    pet = entry["pets"][i]
    classes = bool((entry["solved"].get(pixel_petschool.CLASS_PET_AFTER) or [False])[0])     # 🐣 they've met classes
    if code is None:
        return {"ok": True, "code": pet.get("code") or pixel_petschool.starter(pixel_power.level(entry["solved"])),
                "chips": list(pixel_petschool.CHIPS), "name": pet["name"],
                "class_example": pixel_petschool.class_example(pet["name"]) if classes else None}
    if not isinstance(code, str) or len(code) > pixel_petschool.CODE_MAX:
        return {"error": "That code is too long for a pet."}
    if now - spot.get("schooled", 0) < pixel_petschool.SHOW_GAP and not no_wait(p):
        return {"error": f"{pet['name']} is still doing the last one!"}
    spot["schooled"] = now
    routine, error = pixel_petschool.run(code)
    reply = {"ok": True}
    if entry.get("school_error") and not error:       # 🫙 a bug fixed here goes in the jar too
        bug_catch(p, pixel_bugs.kind(entry["school_error"]), reply, [])
    entry["school_error"] = error or ""
    if error:
        return dict(reply, ran=False, message=error, bug=pixel_bugs.card(pixel_bugs.kind(error)) if pixel_bugs.kind(error) else None)
    first = not any(q.get("routine") for q in entry["pets"])
    pet["code"], pet["routine"] = code, routine
    spot["petshow_at"] = now
    room_event("petshow", seat=spot["seat"], names=routine)
    power_charge(p, "tinker")
    earned = []
    if first:
        pixel_badge(p, "petschool", earned)
        reply["paid"] = pixel_pay(p, pixel_petschool.FIRST_COINS, play=False)
        pixel_feed_add(f"🎓 {hang_name(p)} taught {pet['name']} a routine in code!")
    named = pixel_petschool.class_name(code) if classes else None     # 🐣 a class routine: its self.name names the pet
    if named and named != pet["name"]:
        if named in pixel.PET_NAMES or named == pixel.PETS[pet["kind"]]["name"]:
            pet["name"] = named
            spot["pet"] = pet_row(entry)                     # everyone sees the new name on the pet
            room_event("pet", seat=spot["seat"], pet=spot["pet"])
            reply["named"] = named
        else:
            reply["name_tip"] = f'Pet names come from the list, like "{pixel.PET_NAMES[0]}" or "{pixel.PET_NAMES[1]}". Try one of those in MyPet( ).'
    if named and not entry.get("class_pet_paid"):
        entry["class_pet_paid"] = True
        reply["paid"] = reply.get("paid", 0) + pixel_pay(p, pixel_petschool.CLASS_PET_COINS, play=False)
        pixel_feed_add(f"🐣 {hang_name(p)} made {pet['name']} from their own Python class!")
    pixel_save_soon()
    tricks = sum(isinstance(r, str) for r in routine)
    loop = pixel_petschool.used_loop(code)
    return dict(pets_view(entry), **reply, ran=True, badges=earned,
                message=f"🎓 {pet['name']} learned it! {tricks} trick{'' if tricks == 1 else 's'}{' with a loop' if loop else ''}"
                        f"{' from your own class' if named else ''}. Friends who pat your pet will see it too."
                        + (f" {reply['name_tip']}" if reply.get("name_tip") else ""))


def daily_view(entry):
    day, count = entry["daily"]
    return {"ready": day != pixel_day_name() or bool(entry.get("admin")), "count": count, "every": pixel.DAILY_EVERY}


def room_daily(p):
    """🎁 Opens today's surprise: coins, an egg or something to wear, and a golden egg every few days."""
    entry = pixel_entry(p)
    if not daily_view(entry)["ready"]:
        return {"error": "Come back tomorrow for another surprise!"}
    entry["daily"] = [pixel_day_name(), entry["daily"][1] + 1]
    count, room_for_egg = entry["daily"][1], len(entry["eggs"]) < pixel.EGG_MAX and len(entry["pets"]) + len(entry["eggs"]) < pixel.PET_MAX
    owned = set(pixel_owned(entry))
    wear = [k for k in pixel.BOX_GIFTS if k not in owned]
    roll = random.random()
    if count % pixel.DAILY_EVERY == 0 and room_for_egg:
        prize = {"kind": "egg", "egg": "golden"}
    elif roll < .1 and room_for_egg and winter():        # ❄️ now and then a snow egg, in winter
        prize = {"kind": "egg", "egg": "snow"}
    elif roll < .25 and room_for_egg:
        prize = {"kind": "egg", "egg": "egg"}
    elif roll < .5 and wear:
        prize = {"kind": "wear", "key": random.choice(wear)}
    else:
        prize = {"kind": "coins", "coins": pixel_pay(p, random.randint(*pixel.DAILY_COINS), play=False)}
    if prize["kind"] == "egg":
        entry["eggs"].append({"egg": prize["egg"], "warm": 0})
        prize["name"] = pixel.EGGS[prize["egg"]]["name"]
    elif prize["kind"] == "wear":
        entry["gifts"].append(prize["key"])
        prize["name"] = pixel.GIFTS[prize["key"]]["name"]
    pixel_save_soon()
    return dict(pets_view(entry), ok=True, prize=prize, daily=daily_view(entry), gifts=pixel_owned(entry))


def room_unmake(p, spot, key):
    """🗑 Throws a thing away."""
    if not made_take(p, spot, key):
        return {"error": "bad"}
    pixel_save_soon()
    return dict(made_out(pixel_entry(p)), ok=True)


# 🪩 A dance party: 3 pals in one place pressing Dance within a few seconds of each other. Everyone
# there gets confetti and a banner, and the class party meter goes up by 1, at most once a minute.
DANCE_PARTY_PALS, DANCE_PARTY_SECONDS, DANCE_PARTY_GAP = 3, 4, 60


def dance_party_check(spot):
    room, now = pixel_room, time.time()
    dancing = room.setdefault("dancing", {})
    dancing[spot["seat"]] = (now, spot["loc"])
    together = sorted(s for s, (at, loc) in dancing.items() if now - at <= DANCE_PARTY_SECONDS and loc == spot["loc"])
    if len(together) >= DANCE_PARTY_PALS and now - room.get("dance_party_at", 0) >= DANCE_PARTY_GAP:
        room["dance_party_at"] = now
        room_event("danceparty", loc=spot["loc"], seats=together, x=spot["x"])
        hang_fill(1)
        seats = game_seats()
        for seat in together:
            if seat in seats:
                day_job(players.get(seats[seat][0]), "party")


# 💒 A wedding in the Wedding garden. One student asks a friend there, the friend says yes
# with one tap, and a short ceremony plays for everyone in the garden: guests walk to the
# rows of seats, the couple walks up the aisle to the arch, wedding words come up as
# speech bubbles, then rings, confetti, bells and a bouquet toss. Only one wedding runs at
# a time, and the couple and guests are paid a little at most once each day.
WEDDING_INVITE_SECONDS = 25
WEDDING_SECONDS = 24
WEDDING_GUEST_COINS, WEDDING_COUPLE_COINS = 2, 5
WEDDING_STEPS = ((1.0, "guests"), (3.0, "couple"), (6.2, "vows1"), (9.0, "vows2"),
                 (11.0, "vows3"), (12.5, "rings"), (14.2, "bells"), (16.0, "confetti"),
                 (18.0, "bouquet"), (20.0, "catch"), (21.5, "confetti2"))


def wedding_span():
    """The Wedding garden's left edge and width in the long Hang out world."""
    places = hang_places()
    if "wedding" not in places:
        return None
    left = places.index("wedding") * pixel.PLACE_W
    return left, left + pixel.PLACE_W


def wedding_here(spot):
    span = wedding_span()
    return bool(span and not spot["loc"] and span[0] <= spot["x"] < span[1])


def wedding_seats(count):
    """Rows of seats either side of the aisle, nearest the arch first, as [x, depth]."""
    rows = (.36, .54, .72, .90)
    left, right = (112, 128, 144), (176, 192, 208)
    out = []
    for n in range(min(24, max(0, count))):
        row, col = divmod(n, 6)
        out.append([(left if col < 3 else right)[col % 3], rows[min(row, len(rows) - 1)]])
    return out


def wedding_couple_spots():
    return [[138, .24], [182, .24]]     # inside the arch, far enough apart that their words do not overlap


def wedding_name(seat, fallback="A friend"):
    for spot in pixel_room["here"].values():
        if spot["seat"] == seat:
            return spot["name"]
    return fallback


def wedding_spot(seat):
    return next((s for s in pixel_room["here"].values() if s["seat"] == seat), None)


def wedding_event(phase, x=None, **more):
    span = wedding_span()
    if x is None:
        x = span[0] + pixel.PLACE_W // 2 if span else 0
    room_event("wedding", loc=0, phase=phase, x=x, moment="wedding", **more)


def wedding_view():
    """What a screen needs to draw the chairs and know a wedding is on."""
    w = pixel_room.get("wedding")
    if not w:
        return None
    return {"id": w["id"], "phase": w["phase"], "host": w.get("host"), "partner": w.get("partner"),
            "host_name": wedding_name(w.get("host"), w.get("host_name", "")),
            "partner_name": wedding_name(w.get("partner"), w.get("partner_name", "")),
            "seats": w.get("seats", []), "couple": w.get("couple", []), "catcher": w.get("catcher"),
            "catcher_name": wedding_name(w.get("catcher"), w.get("catcher_name", "")) if w.get("catcher") else ""}


def wedding_clear(phase, **more):
    w = pixel_room.get("wedding")
    if not w:
        return None
    names = {"host": w.get("host"), "partner": w.get("partner"),
             "host_name": wedding_name(w.get("host"), w.get("host_name", "")),
             "partner_name": wedding_name(w.get("partner"), w.get("partner_name", ""))}
    pixel_room["wedding"] = None
    wedding_event(phase, **names, **more)
    return w


def wedding_candidates(host):
    return [s for s in pixel_room["here"].values()
            if s["seat"] != host["seat"] and not s["loc"] and wedding_here(s)]


def wedding_start(p, spot):
    room, now = pixel_room, time.time()
    if room.get("game") and room["game"]["phase"] != "results":
        return {"error": "A game is on right now. Try the wedding after the game."}
    if room.get("birthday"):
        return {"error": "A birthday party is on right now. Try the wedding after the song."}
    if spot["loc"]:
        return {"error": "Step outside, then go to the Wedding garden."}
    if not wedding_here(spot):
        return {"error": "Go to the 💒 Wedding garden first!"}
    if room.get("wedding"):
        return {"error": "A wedding is already happening in the garden. Wait for it to finish."}
    friends = wedding_candidates(spot)
    if not friends:
        return {"error": "Ask a friend to come to the Wedding garden!"}
    room["wedding_serial"] += 1
    room["wedding"] = {"id": room["wedding_serial"], "phase": "pick", "host": spot["seat"],
                       "host_name": spot["name"], "partner": None, "partner_name": "", "guests": [],
                       "at": now, "until": now + WEDDING_INVITE_SECONDS, "step": 0,
                       "seats": [], "couple": [], "catcher": None, "catcher_name": ""}
    candidates = [{"seat": s["seat"], "name": s["name"]} for s in sorted(friends, key=lambda s: s["x"])]
    wedding_event("pick", host=spot["seat"], host_name=spot["name"], candidates=candidates)
    return {"ok": True, "candidates": candidates, "seconds": WEDDING_INVITE_SECONDS}


def wedding_pick(p, spot, data):
    w, now = pixel_room.get("wedding"), time.time()
    if not w or w["phase"] != "pick" or spot["seat"] != w["host"]:
        return {"error": "That wedding has ended. Press 💒 Hold a wedding again."}
    seat = data.get("seat")
    if not isinstance(seat, int) or isinstance(seat, bool):
        return {"error": "Pick a friend from the garden."}
    target = next((s for s in wedding_candidates(spot) if s["seat"] == seat), None)
    if not target:
        return {"error": "That friend is not in the Wedding garden now. Pick another friend."}
    w.update(phase="invite", partner=seat, partner_name=target["name"], until=now + WEDDING_INVITE_SECONDS)
    wedding_event("invite", to=seat, host=w["host"], host_name=spot["name"],
                  partner=seat, partner_name=target["name"])
    return {"ok": True, "seconds": WEDDING_INVITE_SECONDS}


def wedding_cancel(p, spot):
    w = pixel_room.get("wedding")
    if not w or spot["seat"] != w.get("host") or w["phase"] not in ("pick", "invite"):
        return {"error": "That wedding has ended."}
    wedding_clear("cancelled", reason="host_cancelled")
    return {"ok": True}


def wedding_answer(p, spot, yes):
    w, now = pixel_room.get("wedding"), time.time()
    if not w or w["phase"] != "invite" or spot["seat"] != w.get("partner"):
        return {"error": "That wedding invite has ended."}
    if yes and not wedding_here(spot):
        return {"error": "Come back to the 💒 Wedding garden to say yes!"}
    if not yes:
        name = spot["name"]
        wedding_clear("declined", by=spot["seat"], by_name=name, reason="not_now")
        return {"ok": True}
    host = wedding_spot(w["host"])
    if not host or not wedding_here(host):
        wedding_clear("cancelled", reason="host_left")
        return {"error": "The wedding stopped. Ask a friend again!"}
    guests = [s for s in pixel_room["here"].values()
              if s["seat"] not in (w["host"], spot["seat"]) and not s["loc"] and wedding_here(s)]
    guests.sort(key=lambda s: s["x"])
    guests = guests[:24]
    couple = wedding_couple_spots()
    catcher = random.choice(guests) if guests else None
    w.update(phase="ceremony", started=now, step=0, until=now + WEDDING_SECONDS,
             guests=[s["seat"] for s in guests], seats=wedding_seats(24),
             couple=couple, catcher=(catcher["seat"] if catcher else None),
             catcher_name=(catcher["name"] if catcher else ""))
    wedding_event("start", host=w["host"], partner=spot["seat"], host_name=host["name"],
                  partner_name=spot["name"], guests=len(guests), seconds=WEDDING_SECONDS,
                  seats=w["seats"], couple=couple)
    return {"ok": True, "seconds": WEDDING_SECONDS}


def wedding_step(w, key, now):
    span = wedding_span()
    if not span:
        return
    left = span[0]
    host, partner = wedding_spot(w["host"]), wedding_spot(w["partner"])
    arch_x = left + pixel.PLACE_W // 2

    def say(spot, text):
        if spot and not spot["loc"] and wedding_here(spot):
            room_event("say", loc=0, seat=spot["seat"], text=text)

    def move(seat, name):
        spot = wedding_spot(seat)
        if spot and not spot["loc"] and wedding_here(spot):
            room_event("move", loc=0, seat=seat, name=name)

    if key == "guests":
        for n, seat in enumerate(w["guests"]):
            spot = wedding_spot(seat)
            if not spot or spot["loc"] or not wedding_here(spot) or n >= len(w["seats"]):
                continue
            x, y = w["seats"][n]
            room_event("walk", loc=0, seat=seat, x=round(left + x), y=y)
    elif key == "couple":
        for spot, (x, y) in ((host, w["couple"][0]), (partner, w["couple"][1])):
            if spot and not spot["loc"] and wedding_here(spot):
                room_event("walk", loc=0, seat=spot["seat"], x=round(left + x), y=y)
    elif key == "vows1":
        say(host, "Do you promise?")
    elif key == "vows2":
        say(partner, "I do!")
    elif key == "vows3":
        say(host, "I do too!")
    elif key == "rings":
        room_event("fx", loc=0, seat=host["seat"] if host else None, name="hearts", x=arch_x)
        if host: room_event("float", loc=0, seat=host["seat"], text="💍")
        if host: move(host["seat"], "cheer")
        if partner: move(partner["seat"], "cheer")
        wedding_event("rings", host=w["host"], partner=w["partner"],
                      host_name=wedding_name(w["host"]), partner_name=wedding_name(w["partner"]))
    elif key == "bells":
        room_event("fx", loc=0, name="bells", x=arch_x)
        room_event("fx", loc=0, name="march", x=arch_x)
        for seat in [w["host"], w["partner"]] + w["guests"]:
            move(seat, "cheer")
    elif key == "confetti":
        room_event("fx", loc=0, name="confetti", x=arch_x)
    elif key == "bouquet":
        # The catcher may have wandered off. Pick someone still in the garden.
        here = [s for s in pixel_room["here"].values()
                if s["seat"] not in (w["host"], w["partner"]) and not s["loc"] and wedding_here(s)]
        catcher = wedding_spot(w.get("catcher"))
        if not catcher or catcher["loc"] or not wedding_here(catcher):
            catcher = here[0] if here else None
            w["catcher"], w["catcher_name"] = (catcher["seat"], catcher["name"]) if catcher else (None, "")
        room_event("fx", loc=0, name="bouquet", x=arch_x)
        wedding_event("bouquet", host=w["host"], partner=w["partner"],
                      catcher=w.get("catcher"), catcher_name=w.get("catcher_name", ""))
    elif key == "catch":
        catcher = wedding_spot(w.get("catcher"))
        if catcher and not catcher["loc"] and wedding_here(catcher):
            room_event("fx", loc=0, seat=catcher["seat"], name="hearts", x=catcher["x"])
            room_event("say", loc=0, seat=catcher["seat"], text="Catch the flowers!")
            room_event("float", loc=0, seat=catcher["seat"], text="💐", combo=True)
            move(catcher["seat"], "cheer")
            wedding_event("catch", host=w["host"], partner=w["partner"], catcher=catcher["seat"],
                          catcher_name=catcher["name"], x=round(catcher["x"]))
    elif key == "confetti2":
        room_event("fx", loc=0, name="confetti", x=arch_x)
        for seat in [w["host"], w["partner"]]:
            move(seat, "cheer")


def wedding_finish(w):
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    seats = game_seats()
    roles = {w["host"]: "couple", w["partner"]: "couple"}
    roles.update({seat: "guest" for seat in w["guests"]})
    first_reward = False
    paid = 0
    for seat, role in roles.items():
        pair = seats.get(seat)
        if not pair:
            continue
        pid, spot = pair
        player = players.get(pid)
        if not player or not spot or spot["loc"] or not wedding_here(spot):
            continue
        entry = pixel_entry(player)
        if entry.get("wedding_day") == today:
            continue
        entry["wedding_day"] = today
        first_reward = True
        paid += 1
        pixel_pay(player, WEDDING_COUPLE_COINS if role == "couple" else WEDDING_GUEST_COINS)
    if first_reward:
        hang_fill(2)
    host_name = wedding_name(w["host"], w.get("host_name", "A friend"))
    partner_name = wedding_name(w["partner"], w.get("partner_name", "A friend"))
    if host_name == partner_name == "Secret pal":
        host_name, partner_name = "Two secret pals", ""
    said = f"{host_name}{' and ' + partner_name if partner_name else ''} had a wedding! 💒"
    pixel_feed_add(said)
    pixel_save_soon()
    catcher_name = wedding_name(w.get("catcher"), w.get("catcher_name", "")) if w.get("catcher") else ""
    pixel_room["wedding"] = None
    wedding_event("done", host=w["host"], partner=w["partner"], host_name=host_name,
                  partner_name=partner_name, catcher=w.get("catcher"), catcher_name=catcher_name,
                  paid=paid)
    span = wedding_span()
    couple = f"{host_name} & {partner_name}" if partner_name else host_name
    photo_offer("wedding", f"💒 {couple} · {photo_day()}",
                x=(span[0] + pixel.PLACE_W // 2) if span else 0,
                host=w["host"], partner=w["partner"],
                host_name=host_name, partner_name=partner_name)


def wedding_tick(now):
    w = pixel_room.get("wedding")
    if not w:
        return
    if w["phase"] in ("pick", "invite"):
        if now <= w["until"]:
            return
        if w["phase"] == "invite":
            wedding_clear("declined", reason="no_answer", by=w.get("partner"),
                          by_name=wedding_name(w.get("partner"), w.get("partner_name", "")))
        else:
            wedding_clear("cancelled", reason="pick_timeout")
        return
    if w["phase"] != "ceremony":
        return
    host, partner = wedding_spot(w["host"]), wedding_spot(w["partner"])
    if not host or not partner or host["loc"] or partner["loc"] or not wedding_here(host) or not wedding_here(partner):
        wedding_clear("cancelled", reason="couple_left")
        return
    elapsed = now - w["started"]
    while w["step"] < len(WEDDING_STEPS) and elapsed >= WEDDING_STEPS[w["step"]][0]:
        wedding_step(w, WEDDING_STEPS[w["step"]][1], now)
        w["step"] += 1
    if elapsed >= WEDDING_SECONDS:
        wedding_finish(w)


def wedding_leave(seat):
    """A student left the room: stop their wedding rather than leaving everyone waiting."""
    w = pixel_room.get("wedding")
    if not w:
        return
    if seat == w.get("host"):
        wedding_clear("cancelled", reason="host_left")
    elif seat == w.get("partner"):
        wedding_clear("cancelled", reason="partner_left")


# 🎂 A birthday party the teacher starts for one student. Everyone in the Hang out
# comes to the Park, stands in a half circle round the birthday pal by the cake,
# the class sings the real Happy Birthday tune, and then everyone cheers. About 20
# seconds. The birthday child keeps a party crown for the rest of the day and the
# class gets a small once-a-day treat. Nothing is saved in the room itself, so a
# restart or closing the Hang out simply ends the party.
BIRTHDAY_SECONDS = 20
BIRTHDAY_STEPS = ((2.2, "candles"), (3.0, "song"), (8.8, "cheer"), (12.0, "balloons"), (17.2, "hooray"))
BIRTHDAY_COINS, BIRTHDAY_FRIEND_COINS = 10, 2
BIRTHDAY_X, BIRTHDAY_Y = 196, .55             # the birthday pal, in front of the cake table


def birthday_span():
    places = hang_places()
    return places.index("park") * pixel.PLACE_W if "park" in places else 0


def birthday_spot(seat):
    return next((s for s in pixel_room["here"].values() if s["seat"] == seat), None)


def birthday_name(seat, fallback="A friend"):
    spot = birthday_spot(seat)
    return spot["name"] if spot else fallback


def birthday_spots(count):
    """Spots in a half circle in front of the birthday pal, in rows that spread out.
    They are relative to the Park's left edge, like the wedding seats."""
    out, made = [], 0
    for row, cap in enumerate((8, 10, 12, 14)):
        if made >= count:
            break
        n = min(cap, count - made)
        rx, ry = 46 + row * 36, .26 + row * .10
        mid = (n - 1) / 2
        for j in range(n):
            t = (j - mid) / max(1, mid)
            angle = math.radians(90 - 60 * t)       # 30° to 150°: the front half of a circle
            x = BIRTHDAY_X + math.cos(angle) * rx
            y = BIRTHDAY_Y + math.sin(angle) * ry
            out.append([round(max(24, min(pixel.PLACE_W - 24, x))), round(min(.98, y), 2)])
        made += n
    return out


def birthday_view():
    b = pixel_room.get("birthday")
    if not b:
        return None
    return {"id": b["id"], "seat": b["seat"], "name": birthday_name(b["seat"], b.get("name", "A friend")),
            "phase": b["phase"], "x": b.get("x", birthday_span() + BIRTHDAY_X), "y": b.get("y", BIRTHDAY_Y),
            "seconds": max(0, round(b["started"] + BIRTHDAY_SECONDS - time.time()))}


def birthday_event(phase, **more):
    b = pixel_room.get("birthday")
    more.setdefault("id", b.get("id", 0) if b else 0)
    room_event("birthday", loc=None, moment="birthday", phase=phase,
               x=birthday_span() + BIRTHDAY_X, y=BIRTHDAY_Y, **more)


def birthday_start(spot, kid):
    """Bring everyone in the Hang out to the Park and start the party."""
    room, now, left = pixel_room, time.time(), birthday_span()
    party = list(room["here"].values())
    before = [{"seat": s["seat"], "loc": s["loc"], "x": s["x"], "y": s["y"]} for s in party]
    room["birthday_serial"] += 1
    b = {"id": room["birthday_serial"], "phase": "party", "seat": spot["seat"], "name": spot["name"],
         "started": now, "until": now + BIRTHDAY_SECONDS, "step": 0,
         "before": before, "people": [s["seat"] for s in party],
         "x": left + BIRTHDAY_X, "y": BIRTHDAY_Y, "reason": ""}
    room["birthday"] = b
    # Friends in a home come out too, so the whole class is really in the Park.
    for s in party:
        if s["loc"]:
            room_go(s, 0, s.get("outside", 160), .5)
    friends = [s for s in party if s["seat"] != spot["seat"]]
    spots = birthday_spots(len(friends))
    for s in party:
        if s["seat"] == spot["seat"]:
            x, y = left + BIRTHDAY_X, BIRTHDAY_Y
        elif spots:
            x, y = spots.pop(0)
            x += left
        else:
            x, y = left + BIRTHDAY_X, BIRTHDAY_Y + .8
        s.update(x=round(x), y=y, rest=None, did=[DOING["birthday"], now])
        s.pop("bite", None)
        room_event("walk", loc=0, seat=s["seat"], x=s["x"], y=s["y"])
    # A birthday crown for the rest of the day, not a shop gift.
    entry = pixel_entry(kid)
    entry["birthday_crown_day"] = pixel_day_name()
    spot["crown"] = True
    b["name"] = spot["name"]
    room_event("crown", loc=0, seat=spot["seat"], on=True)
    birthday_event("start", seat=spot["seat"], name=spot["name"], count=len(party))
    return {"ok": True, "name": kid["name"], "seconds": BIRTHDAY_SECONDS, "count": len(party)}


def birthday_restore(b):
    """Walk everyone back to where they were before the party."""
    for row in b.get("before", []):
        spot = birthday_spot(row["seat"])
        if not spot or spot["loc"] != 0:
            continue
        if row["loc"]:
            room_go(spot, row["loc"], row["x"], row["y"])
        else:
            spot.update(x=row["x"], y=row["y"], rest=None)
            room_event("walk", loc=0, seat=spot["seat"], x=row["x"], y=row["y"])


def birthday_step(b, key, now):
    left = birthday_span()
    x = left + BIRTHDAY_X
    here = [s for s in pixel_room["here"].values() if s["seat"] in b["people"] and not s["loc"]]
    name = birthday_name(b["seat"], b.get("name", "A friend"))
    if key == "candles":
        room_event("fx", loc=0, name="cake", x=x, birthday=True)
        birthday_event("candles", seat=b["seat"], name=name)
    elif key == "song":
        birthday_event("song", seat=b["seat"], name=name, seconds=6)
    elif key == "cheer":
        for s in here:
            room_event("move", loc=0, seat=s["seat"], name="cheer")
        room_event("fx", loc=0, name="confetti", x=x, birthday=True)
        birthday_event("cheer", seat=b["seat"], name=name)
    elif key == "balloons":
        birthday_event("balloons", seat=b["seat"], name=name)
    elif key == "hooray":
        for s in here:
            room_event("move", loc=0, seat=s["seat"], name="cheer")
        room_event("fx", loc=0, name="confetti", x=x, birthday=True)
        birthday_event("hooray", seat=b["seat"], name=name)


def start_waited_shower():
    """Start a star shower the teacher asked for during a birthday, now the party is over."""
    if not pixel_room.pop("shower_after_birthday", False):
        return
    if pixel_room["open"] and not pixel_room["shower"]:
        room_start_shower()


def birthday_finish(b):
    today = pixel_day_name()
    seats, paid = game_seats(), 0
    for seat in b.get("people", []):
        pair = seats.get(seat)
        if not pair:
            continue
        pid, spot = pair
        if not spot or spot["loc"]:
            continue
        player = players.get(pid)
        if not player:
            continue
        entry = pixel_entry(player)
        if entry.get("birthday_day") == today:
            continue
        entry["birthday_day"] = today
        pixel_pay(player, BIRTHDAY_COINS if seat == b["seat"] else BIRTHDAY_FRIEND_COINS, play=False)
        paid += 1
    name = birthday_name(b["seat"], b.get("name", "A friend"))
    if paid:
        hang_fill(2)
    pixel_feed_add(f"🎂 The class sang Happy Birthday to {name}!")
    birthday_restore(b)
    pixel_room["birthday"] = None
    birthday_event("done", id=b["id"], seat=b["seat"], name=name, paid=paid)
    start_waited_shower()
    pixel_save_soon()


def birthday_clear(phase, reason="", **more):
    b = pixel_room.get("birthday")
    if not b:
        return None
    name = birthday_name(b["seat"], b.get("name", "A friend"))
    birthday_restore(b)
    pixel_room["birthday"] = None
    birthday_event(phase, id=b["id"], seat=b["seat"], name=name, reason=reason, **more)
    start_waited_shower()
    return b


def birthday_tick(now):
    b = pixel_room.get("birthday")
    if not b:
        return
    spot = birthday_spot(b["seat"])
    if not spot or spot["loc"]:
        birthday_clear("cancelled", reason="birthday_left")
        return
    elapsed = now - b["started"]
    while b["step"] < len(BIRTHDAY_STEPS) and elapsed >= BIRTHDAY_STEPS[b["step"]][0]:
        birthday_step(b, BIRTHDAY_STEPS[b["step"]][1], now)
        b["step"] += 1
    if elapsed >= BIRTHDAY_SECONDS:
        birthday_finish(b)


def birthday_leave(seat):
    """The birthday child left: stop the party instead of leaving everyone waiting."""
    b = pixel_room.get("birthday")
    if b and seat == b["seat"]:
        birthday_clear("cancelled", reason="birthday_left")


def birthday_crowns_today():
    """A crown is for one day only. Clear it if the clock has rolled past midnight."""
    if not any(s.get("crown") for s in pixel_room["here"].values()):
        return
    today = pixel_day_name()
    for pid, spot in list(pixel_room["here"].items()):
        if not spot.get("crown"):
            continue
        player = players.get(pid)
        if not player or pixel_entry(player).get("birthday_crown_day") != today:
            spot["crown"] = False
            room_event("crown", loc=spot["loc"], seat=spot["seat"], on=False)


def birthday_openhouse_words(names):
    """Say which open houses the birthday ended, in plain words for the teacher."""
    if len(names) == 1:
        who, houses = f"{names[0]}'s", "open house ended"
    else:
        who = ", ".join(f"{name}'s" for name in names[:-1]) + f" and {names[-1]}'s"
        houses = "open houses ended"
    return f"🎂 Started. ({who} {houses} so everyone could come.)"


def birthday_teacher(data):
    """The teacher's 🎂 Birthday! button, from a student's row on the teacher page."""
    room = pixel_room
    if not room["open"]:
        return {"error": "Open the Hang out first."}
    name = data.get("name")
    if not isinstance(name, str) or not name:
        return {"error": "Pick a student first."}
    kid = next((q for q in players.values() if q.get("pixel") and q["name"] == name), None)
    if not kid:
        return {"error": "No student with that name."}
    spot = next((s for s in room["here"].values() if s["real"] == name), None)
    if not spot:
        return {"error": f"{name} isn't in the Hang out now. Ask them to join first."}
    if room.get("birthday"):
        return {"error": "A birthday party is already on. Wait for it to finish."}
    if room.get("wedding"):
        return {"error": "A wedding is on right now. Wait for it to finish."}
    if room.get("game") and room["game"]["phase"] != "results":
        return {"error": "A game is on right now. Press ⏹ End this game first."}
    houses = [o["host_name"] for o in room.get("openhouses", [])]
    out = birthday_start(spot, kid)
    if houses:
        out.update(openhouse_ended=len(houses), message=birthday_openhouse_words(houses))
    return out


def room_free_spot(lo, hi, me=None):
    """Somewhere between lo and hi with room around it, so a class arriving together isn't one heap
    of pals. Spots go left to right, back row and front row in turn; the first one clear of every
    pal outside wins, or the least crowded if none is."""
    others = [s for s in pixel_room["here"].values() if not s["loc"] and s is not me]
    step = 48 if len(others) < 11 else 30          # pals are drawn smaller once more than 11 are about
    clear = math.hypot(step, pixel.GROUND_DEEP / 2) - 2     # a neighbour one spot along, in the other row
    best, roomiest = (lo + 24, .5), -1
    for i, x in enumerate(range(lo + 24, hi - 16, step)):
        y = .3 if i % 2 else .8
        near = min((game_distance({"x": x, "y": y}, s) for s in others), default=1e9)
        if near >= clear:
            return x, y
        if near > roomiest:
            best, roomiest = (x, y), near
    return best


def room_leave(pid):
    spot = pixel_room["here"][pid]
    train_drop(spot)
    wedding_leave(spot["seat"])
    birthday_leave(spot["seat"])
    pixel_room["here"].pop(pid)
    if pid in stall_claims():          # 🏪 a stall with nothing on it is free again once its owner goes
        market_changed()
    openhouse_host_gone(spot["seat"])
    room_event("leave", loc=spot["loc"], seat=spot["seat"])


def room_do(p, data):
    room_keep_up()
    room = pixel_room
    if p["id"] not in room["here"] or not room["open"]:      # these work from Code too, even in lesson time or with the Hang out closed
        if data.get("what") == "title":       # 🏷️ put on from the treasure card
            return room_title(p, None, data.get("key"))
        if data.get("what") == "card":        # 🗂️ like titles, a card can be saved with the Hang out closed
            return room_card(p, None, data.get("code"))
        if data.get("what") == "pet" and data.get("do") == "feed":     # 🍓
            return pet_feed(p, None, data.get("pet"))
    if not room["open"]:
        return {"error": "The Hang out is closed."}
    spot = room["here"].get(p["id"])
    what = data.get("what")
    if not isinstance(what, str):
        return {"error": "bad"}
    if what != "leave" and lesson_of(p):
        return {"error": "📚 It's lesson time! Finish your missions first."}
    if what == "join":
        entry = pixel_entry(p)
        if pixel_hang_needs(entry):
            return {"error": "locked"}
        pixel_day_touch(p)
        if not spot:
            if not room["here"]:
                room["cave"].update(lit=[None] * pixel_bolt.CAVE_STONES, open=False)      # 🪨 a new class: the door is shut again
                room["next_shower"] = time.time() + SHOWER_FIRST
            room["seats"] += 1
            x, y = room_free_spot(0, hang_width())
            spot = room["here"][p["id"]] = {
                "seat": room["seats"], "name": hang_name(p), "real": p["name"], "x": x, "y": y,
                "mood": None, "rest": None, "seen": time.time(), "pal": room_compact(pixel_pal(entry)), "buddies": room_buddies(entry), "wear": dict(entry["wear"]),
                "wear_art": wear_art(entry), "hold": hold_art(entry), "loc": 0, "prop": False, "hid": bool(entry.get("hide_name")),
                "crown": bool(entry.get("birthday_crown_day") == pixel_day_name()), "pet": pet_row(entry),
                "lv": pixel.pal_level(entry["earned"])[0], "power_at": time.time(), "bolt": bolt_row(entry), "title": title_of(entry), "belt": belt_icon(entry),
                "card": entry.get("card")}
            power_touch(p)
            room_event("join", loc=0, member=room_row(spot))
        return {"ok": True, "you": spot["seat"]}
    if not spot and what == "wear":      # 🔓 put on from the card for something just won, without being in the Hang out
        return room_wear(p, None, data.get("slot"), data.get("item"))
    if not spot:
        return {"error": "join"}
    spot["seen"] = time.time()
    seat = spot["seat"]
    label = data.get("name") if what == "move" else what
    if power_stops(p, spot, what, data):
        return {"error": POWER_WORDS, "sleepy": True}
    did = DOING.get(label) if isinstance(label, str) else None
    if did:
        spot["did"] = [did, spot["seen"]]
    if what == "game":
        return game_action(p, spot, data)
    if what == "wedding":
        return wedding_start(p, spot)
    if what == "wedding_pick":
        return wedding_pick(p, spot, data)
    if what in ("wedding_yes", "wedding_no"):
        return wedding_answer(p, spot, what == "wedding_yes")
    if what == "wedding_cancel":
        return wedding_cancel(p, spot)
    if what == "openhouse":
        return room_openhouse(p, spot, data)
    game = room.get("game")
    if game and seat in game["joined"]:
        playing = game["phase"] in ("hiding", "drawing", "playing")
        dressing = game["kind"] == "fashion" and game["phase"] in ("dressing", "runway")
        if playing or dressing:
            if what == "walk":
                return game_walk(spot, data)
            # At the fashion show, trying things on is part of the game.
            allowed = dressing and what in ("wear", "say", "move", "feel", "fx", "clap", "hidename")
            if what != "leave" and not allowed and not (game["kind"] in STILL_GAMES and what in ("clap", "say")):     # players can cheer each other on
                return {"error": "You're in a game! Play it, or press Leave game in Games to do this."}
    if what in ("five", "give", "shake", "hop") and game and game["phase"] in ("hiding", "drawing", "playing") and data.get("seat") in game["joined"]:
        return {"error": "Your friend is playing a game right now."}
    if what == "photo":                # 📸 after the game check: a player in a round plays first
        return room_photo(p, spot, data)
    if what == "leave":
        room_leave(p["id"])
        game_tick(time.time())
    elif what == "home":
        return room_home(p, spot, data)
    elif what in ("furnish", "unfurnish", "look", "style"):
        return room_furnish(p, spot, data)
    elif what == "buy":
        return room_buy(p, data.get("key"))
    elif what == "mystery":
        return room_mystery(p)
    elif what == "wish":
        return room_wish(p, data.get("key"))
    elif what == "heart":
        return room_heart(p, spot)
    elif what == "fish":
        return room_fish(p, spot, data)
    elif what == "climb":
        return room_climb(spot, data)
    elif what == "plan":
        return room_plan(p, spot, data)
    elif what == "island":
        return island_do(p, spot, data)
    elif what == "dig":
        return room_dig(p, spot)
    elif what == "secret":
        return room_secret(p, spot, data)
    elif what == "goal":
        return room_goal(p, data.get("key"))
    elif what == "walk":
        x, y = room_number(data.get("x"), *room_span(spot)), room_number(data.get("y"), 0, 1)
        if x is None or y is None:
            return {"error": "bad"}
        spot["x"], spot["y"], spot["rest"] = round(x), round(y, 2), None
        spot.pop("bite", None)
        for s in train_riders(spot):       # 🚂 the cars come along
            s["x"], s["y"] = spot["x"], spot["y"]
        room_event("walk", seat=seat, x=spot["x"], y=spot["y"])
    elif what == "rest" and data.get("name") in pixel.ROOM_RESTS:
        if "x" in data or "y" in data:
            x, y = room_number(data.get("x"), *room_span(spot)), room_number(data.get("y"), 0, 1)
            if x is None or y is None:
                return {"error": "bad"}
            spot["x"], spot["y"] = round(x), round(y, 2)
        spot["rest"] = data["name"]
        room_event("rest", seat=seat, name=data["name"], x=spot["x"], y=spot["y"])
    elif what == "move" and data.get("name") in pixel.ROOM_MOVES:
        room_event("move", seat=seat, name=data["name"])
        if data["name"] == "dance":
            dance_party_check(spot)
    elif what == "feel" and data.get("name") in pixel.FEELINGS:
        spot["mood"] = data["name"]
        room_event("feel", seat=seat, name=data["name"])
    elif what == "say":
        text = data.get("text")
        text = " ".join(text.split())[:pixel.LIVE_WORDS_MAX] if isinstance(text, str) else ""
        if not text or not (text in pixel.ROOM_SAYS or room["words"]):
            return {"error": "bad"}
        room_event("say", seat=seat, text=text)
    elif what == "fx" and data.get("name") in pixel.ROOM_FX:
        room_event("fx", seat=seat, name=data["name"], x=spot["x"])
    elif what == "go" and data.get("seat") is not None:          # 👫 next to a friend who's outside
        friend = next((s for s in room["here"].values() if s["seat"] == data["seat"] and s is not spot), None)
        if not friend or friend["loc"]:
            return {"error": "Your friend isn't outside right now."}
        x, y = room_free_spot(max(0, round(friend["x"]) - 90), min(hang_width(), round(friend["x"]) + 90), spot)
        if spot["loc"]:
            room_go(spot, 0, x, y)
            return {"ok": True}
        spot["x"], spot["y"], spot["rest"] = x, y, None
        spot.pop("bite", None)
        room_event("go", seat=seat, x=spot["x"], y=spot["y"])
    elif what == "go" and data.get("name") in hang_places():
        left = hang_places().index(data["name"]) * pixel.PLACE_W
        x, y = room_free_spot(left, left + pixel.PLACE_W, spot)
        if spot["loc"]:
            room_go(spot, 0, x, y)
            return {"ok": True}
        spot["x"], spot["y"], spot["rest"] = x, y, None
        spot.pop("bite", None)
        room_event("go", seat=seat, x=spot["x"], y=spot["y"])
    elif what == "toy" and data.get("name") in (pixel.HOME_TOYS if spot["loc"] else pixel.HANG_TOYS):     # at home, the furniture
        x, y, now = room_number(data.get("x"), *room_span(spot)), room_number(data.get("y"), 0, 1), time.time()
        if x is None or y is None:
            return {"error": "bad"}
        if now - spot.get("toyed", 0) < pixel.TOY_GAP:
            return {"error": "wait"}
        spot["toyed"], spot["x"], spot["y"], spot["rest"] = now, round(x), round(y, 2), None
        place = hang_places()[max(0, min(len(hang_places()) - 1, spot["x"] // pixel.PLACE_W))]
        theirs = None if spot["loc"] else tinkers_now().get((place, data["name"]))
        room_toy(spot, data["name"], theirs and theirs["steps"])
    elif what == "place":
        return room_place(p, spot, data)
    elif what == "unplace":
        if spot["loc"]:
            if spot["loc"] == home_of(pixel_entry(p))["id"]:
                home_unplace(p, lambda r: r["id"] == data.get("piece"))
        else:
            room_unplace(lambda r: r["id"] == data.get("piece") and r["owner"] == p["id"])
    elif what == "find":
        return room_find(p, spot, data.get("key"))
    elif what == "tinker":
        return room_tinker(p, spot, data)
    elif what == "bolt":
        return room_bolt(p, spot, data)
    elif what == "shake":
        return room_shake(p, spot, data)
    elif what == "hop":
        return room_hop(spot, data)
    elif what == "cave":
        return room_cave(p, spot, data)
    elif what == "bell":
        return room_bell(p, spot, data)
    elif what == "magic":
        return room_magic(p, spot, data.get("key"))
    elif what == "title":
        return room_title(p, spot, data.get("key"))
    elif what == "card":
        return room_card(p, spot, data.get("code"))
    elif what == "cardshow":               # 🗂️ the card pops up over the pal, for everyone here
        facts = pixel_entry(p).get("card")
        if not facts:
            return {"error": "Make your card first: 🧢 Me → My card."}
        if time.time() - spot.get("card_shown", 0) < CARD_SHOW_GAP:
            return {"error": "Your card is still showing!"}
        spot["card_shown"] = time.time()
        text = "🗂️"
        for name, value in facts:
            more = f" {name}: {value}" if text == "🗂️" else f" · {name}: {value}"
            if len(text) + len(more) > pixel.LIVE_WORDS_MAX:
                break
            text += more
        room_event("say", seat=seat, text=text)
    elif what == "ride":
        return room_ride(p, spot, data.get("key"))
    elif what == "chest":
        return room_chest(p, spot, data)
    elif what == "present":
        return room_present(p, spot, data.get("i"))
    elif what == "bugwild":
        return room_bugwild(p, spot, data)
    elif what == "swarm":
        return room_swarm(p, spot, data)
    elif what == "snowball":
        return room_snowball(p, spot)
    elif what == "ornament":
        return room_ornament(p, spot, data)
    elif what == "mural":
        return room_mural(p, spot, data)
    elif what == "paint":
        return room_paint(p, spot, data)
    elif what == "market":
        return room_market(p, spot, data)
    elif what == "poke":
        return thing_poke(p, spot, data)
    elif what == "mymove":
        return room_my_move(p, spot)
    elif what == "codebar":
        return room_codebar(p, spot, data)
    elif what == "ticketbuy":
        return room_ticket_buy(p, data.get("key"))
    elif what == "perform":
        return room_perform(p, spot, data)
    elif what == "clap":
        target = next((s for s in room["here"].values() if s["seat"] == data.get("seat")), None)
        now = time.time()
        if not target or target is spot or target["loc"] != spot["loc"] or now >= max(target.get("move_until", 0), target.get("cheer_until", 0)):
            return {"error": "bad"}
        if now - spot.get("clapped", 0) >= CLAP_GAP:
            spot["clapped"] = now
            target["claps"] = target.get("claps", 0) + 1
            room_event("clap", seat=target["seat"], claps=target["claps"])
            target_p = next((players.get(pid) for pid, s in room["here"].items() if s is target), None)
            if target_p:
                pixel_day_kid(target_p)["claps"] += 1
            day_job(p, "clap")
    elif what == "five":
        return room_high_five(p, spot, data.get("seat"))
    elif what == "kind":
        return kind_word(p, data.get("to"), data.get("word"))
    elif what == "catch":
        return room_catch(p, spot, data.get("star"))
    elif what == "wear":
        return room_wear(p, spot, data.get("slot"), data.get("item"))
    elif what == "sew":
        return room_sew(p, spot, data)
    elif what == "unsew":
        return room_unsew(p, spot, data.get("item"))
    elif what == "make":
        return room_make(p, data)
    elif what == "rename":
        return room_rename(p, data)
    elif what == "make_again":
        return room_make_again(p, data.get("design"))
    elif what == "design_forget":
        return room_design_forget(p, data.get("design"))
    elif what == "give":
        return room_give(p, spot, data)
    elif what == "eat":
        return room_eat(p, spot, data.get("item"))
    elif what == "hold":
        return room_hold(p, spot, data.get("item"))
    elif what == "unmake":
        return room_unmake(p, spot, data.get("item"))
    elif what == "pet":
        return room_pet(p, spot, data)
    elif what == "daily":
        return room_daily(p)
    elif what == "bag":
        return dict(made_out(pixel_entry(p)), ok=True)
    elif what == "toss":         # 🧸 plays with the toy in its hands
        now = time.time()
        if not spot.get("hold"):
            return {"error": "Hold a toy first."}
        if now - spot.get("toyed", 0) < pixel.TOY_GAP:
            return {"error": "wait"}
        spot["toyed"] = now
        room_event("toss", seat=seat)
    elif what == "buddies":
        entry = pixel_entry(p)
        entry["buddies_on"] = bool(data.get("on"))
        spot["buddies"] = room_buddies(entry)
        room_event("pal", seat=seat, pal=spot["pal"], buddies=spot["buddies"])
        pixel_save_soon()
        return {"ok": True, "on": entry["buddies_on"]}
    elif what == "hidename":
        pixel_entry(p)["hide_name"] = bool(data.get("on"))
        spot["name"] = hang_name(p)
        spot["hid"] = bool(pixel_entry(p)["hide_name"])
        room_event("name", seat=seat, name=spot["name"], hid=spot["hid"], title="" if spot["hid"] else spot.get("title", ""))
        pixel_save_soon()
        return {"ok": True, "on": pixel_entry(p)["hide_name"]}
    elif what == "nick":                 # 🏷️ a display name; empty goes back to the login name
        nick = clean_player_name(data.get("name", ""))[:pixel.MADE_NAME_MAX]
        why = nick and nick_problem(p, nick)
        if why:
            return {"error": why}
        pixel_entry(p)["nick"] = nick
        spot["name"] = hang_name(p)
        room_event("name", seat=seat, name=spot["name"], hid=spot["hid"], title="" if spot["hid"] else spot.get("title", ""))
        pixel_save_soon()
        return {"ok": True, "nick": nick}
    elif what == "prop_keep":
        return prop_keep(p)
    elif what == "prop":
        # Prop hunt: your pal sits still as a plain picture, with no face and no name tag.
        spot["prop"] = bool(data.get("on"))
        room_event("prop", seat=seat, on=spot["prop"])
        return {"ok": True, "on": spot["prop"]}
    elif what == "pal":
        entry = pixel_entry(p)
        chosen = next((d for d in entry["drawings"] if d["key"] == data.get("key") and set(d["frames"][0]) != {"."}), None)
        if not chosen:
            return {"error": "No such drawing."}
        entry["pal"] = chosen["key"]
        spot["pal"], spot["buddies"] = room_compact(chosen), room_buddies(entry)
        room_event("pal", seat=seat, pal=spot["pal"], buddies=spot["buddies"])
        pixel_save_soon()
        return {"ok": True, "pal": chosen["key"]}
    else:
        return {"error": "bad"}
    return {"ok": True}


def pixel_picture_of(pal):
    return {"size": pal["size"], "palette": pal["palette"], "frame": pal["frames"][0]}


def pixel_picture(entry):
    """The first frame of a student's pal, for the teacher's list."""
    pal = pixel_pal(entry)
    return None if pal is pixel.PIP else pixel_picture_of(pal)


def pixel_where_class(entry, at):
    """The "Where the class is" tile for one student: "not" until they have
    run anything, "done" once every mission has a first star, or the chapter
    of the open, unfinished mission they are on."""
    started = sum(1 for key in pixel.LEVEL_ORDER if (entry["solved"].get(key) or [False])[0])
    if not started and not any(entry["runs"].values()):
        return "not"
    if started == len(pixel.LEVEL_ORDER):
        return "done"
    return pixel.CHAPTERS[pixel.LEVEL_BY_KEY[pixel.LEVEL_ORDER[at]]["chapter"]]["key"]


def pixel_class_strip(rows):
    """One count per chapter for the teacher's strip, plus Not started and All done."""
    chapters = [{"key": ch["key"], "icon": ch["icon"], "name": ch["name"],
                 "short": pixel.CHAPTER_SHORT.get(ch["key"], ch["name"]), "count": 0}
                for ch in pixel.CHAPTERS]
    by_key = {ch["key"]: ch for ch in chapters}
    not_started = all_done = 0
    for row in rows:
        if row["place"] == "not":
            not_started += 1
        elif row["place"] == "done":
            all_done += 1
        elif row["place"] in by_key:
            by_key[row["place"]]["count"] += 1
    return {"chapters": chapters, "not_started": not_started, "all_done": all_done}


def pixel_recap_shoutouts(day, kids):
    """3 to 5 kind shout-outs for today, never the same student twice and never a
    "worst" or a last place. Names go through hang_name, like the projector's tags."""
    offered = []

    def name_of(pid):
        p = players.get(pid)
        return hang_name(p) if p else None

    def offer(icon, pid, text):
        if pid and name_of(pid):
            offered.append({"pid": pid, "icon": icon, "text": text.format(name=name_of(pid))})

    def most(key):
        return max(kids.items(), key=lambda kv: kv[1].get(key, 0), default=None)

    # 🧠 Learning first: what students remembered, read and mastered.
    best = most("mastered")
    if best and best[1].get("mastered", 0):
        n = best[1]["mastered"]
        offer("💎", best[0], "{name} mastered " + str(n) + " mission" + ("s" if n != 1 else "") + " today 💎")
    best = most("memory")
    if best and best[1].get("memory", 0) >= 2:
        offer("🧠", best[0], "{name} typed " + str(best[1]["memory"]) + " lines from memory today 🧠")
    best = most("squashed")
    if best and best[1].get("squashed", 0) >= 3:        # 🐞 kept going after errors: the most worth cheering
        offer("🐞", best[0], "{name} squashed " + str(best[1]["squashed"]) + " bugs today. Never gave up! 🐞")
    best = most("quiz_perfect")
    if best and best[1].get("quiz_perfect", 0):
        offer("🔮", best[0], "{name} got every question right in Pip's Quiz 🔮")
    chapters = {ch["key"]: ch for ch in pixel.CHAPTERS}
    for key in [k for k in day.get("chapters", []) if k in chapters][:2]:
        pid = (day.get("first_chapter") or {}).get(key)
        if pid:
            ch = chapters[key]
            offer(ch["icon"], pid, "{name} was first to reach " + ch["icon"] + " " + ch["name"] + " today")
    first = day.get("first_mission") or {}
    if first.get("pid"):
        offer("⭐", first["pid"], "{name} was first to finish a mission today: " + first.get("name", "a mission"))
    first = day.get("first_drawing") or {}
    if first.get("pid"):
        offer("🎨", first["pid"], "{name} made a new drawing today")
    best = most("claps")
    if best and best[1].get("claps", 0):
        offer("👏", best[0], "{name} got the most claps today: " + str(best[1]["claps"]) + " 👏")
    first = day.get("first_show") or {}
    if first.get("pid"):
        offer("🎤", first["pid"], "{name} was first to perform a show today 🎤")
    first = day.get("first_game") or {}
    if first.get("pid"):
        icon = GAME_RECAP_ICONS.get(first.get("kind"), "🎮")
        offer(icon, first["pid"], "{name} was in the class's first game today: "
              + icon + " " + GAME_RECAP_NAMES.get(first.get("kind"), "a game"))
    best = most("fish")
    if best and best[1].get("fish", 0) >= 2:
        offer("🎣", best[0], "{name} caught " + str(best[1]["fish"]) + " fish today 🎣")
    best = most("gems")
    if best and best[1].get("gems", 0):
        offer("💎", best[0], "{name} found " + str(best[1]["gems"]) + " gems today 💎")
    best = most("top_level")
    if best and best[1].get("top_level", 0) >= 2:
        offer("⭐", best[0], "{name}'s pal reached level " + str(best[1]["top_level"]) + " today ⭐")
    best = most("stars")
    if best and best[1].get("stars", 0) >= 2:
        offer("⭐", best[0], "{name} earned " + str(best[1]["stars"]) + " stars today ⭐")
    best = most("games")
    if best and best[1].get("games", 0) >= 2:
        offer("🎮", best[0], "{name} finished " + str(best[1]["games"]) + " games today 🎮")
    best = most("turns")
    if best and best[1].get("turns", 0):
        n = best[1]["turns"]
        offer("🎨", best[0], "{name} did " + str(n) + " Your turn" + ("s" if n != 1 else "") + " today 🎨")
    best = most("fixes")
    if best and best[1].get("fixes", 0):
        n = best[1]["fixes"]
        offer("🐞", best[0], "{name} fixed " + str(n) + " bug" + ("s" if n != 1 else "") + " today 🐞")
    shiny = day.get("first_shiny") or {}
    if shiny.get("pid"):
        offer("✨", shiny["pid"], "{name} hatched a SHINY " + shiny.get("name", "pet").lower() + " today ✨")
    best = most("pats")
    if best and best[1].get("pats", 0) >= 3:
        offer("💕", best[0], "{name} gave friends' pets " + str(best[1]["pats"]) + " pats today 💕")
    for pid in kids:                      # a kind fallback, so a quiet day still has a few
        offer("👋", pid, "{name} joined in today")
    picked, used, used_names = [], set(), set()
    for item in offered:
        name = name_of(item["pid"])
        if item["pid"] in used or name in used_names:
            continue
        used.add(item["pid"])
        used_names.add(name)
        picked.append({"who": hashlib.sha1(item["pid"].encode()).hexdigest()[:12],
                       "icon": item["icon"], "text": item["text"]})
        if len(picked) == 5:
            break
    return picked


def pixel_recap_view():
    """Everything honest to say about today. A missing count is just left out by the page."""
    day = pixel_day()
    kids = day.get("kids") or {}
    chapters = []
    for key in day.get("chapters", []):
        ch = next((c for c in pixel.CHAPTERS if c["key"] == key), None)
        if ch:
            chapters.append({"key": key, "icon": ch["icon"], "name": ch["name"],
                             "short": pixel.CHAPTER_SHORT.get(key, ch["name"])})
    games = [{"key": kind, "icon": GAME_RECAP_ICONS.get(kind, "🎮"),
              "name": GAME_RECAP_NAMES.get(kind, kind), "count": day.get("games", {}).get(kind, 0)}
             for kind in GAME_KINDS if day.get("games", {}).get(kind)]
    return {"day": pixel_day_name(), "students": len(set(day.get("players") or []) | set(kids)),
            "missions": day.get("missions", 0), "stars": day.get("stars", 0),
            "chapters": chapters, "turns": day.get("turns", 0), "fixes": day.get("fixes", 0),
            "games": games, "shows": day.get("shows", 0), "fish": day.get("fish", 0),
            "gems": day.get("gems", 0), "drawings": day.get("drawings", 0), "hatched": day.get("hatched", 0),
            "levels": day.get("levels", 0), "memory": day.get("memory", 0), "quizzes": day.get("quizzes", 0),
            "quiz_perfect": day.get("quiz_perfect", 0), "mastered": day.get("mastered", 0), "squashed": day.get("squashed", 0), "goal": pixel_goal_view(), "team_goal": team_goal_view(), "party": hang_view(), "unlocks": list(day.get("unlocks") or []),
            "shoutouts": pixel_recap_shoutouts(day, kids)}


def pixel_recap_show():
    """📋 Put today's recap on the projector, like 🎬 Big screen: an event and a poll fallback."""
    payload = pixel_recap_view()
    pixel_recap["n"] += 1
    payload = dict(payload, recap_id=pixel_recap["n"])
    pixel_recap["recap"] = payload
    room_event("recap", **payload)
    return {"ok": True, "students": payload["students"], "missions": payload["missions"],
            "stars": payload["stars"]}


SAME_PROBLEM_SECONDS = 10 * 60     # a last Show time this recent, that went wrong, counts as "right now"
# 🧩 The idea behind a message, so different words for one lesson count together. First match wins.
SAME_PROBLEM_KINDS = (("quotes", r'quote|  "  at both ends|Words need'), ("indent", r"pushed in|line up|too far to the right|Tab"), ("colon", r"  :  "),
                      ("brackets", r"bracket|  \( \)  |  \)  "), ("small", r"small letters|Capital letters"), ("spelling", r"Did you mean|I don't know"))


def pixel_same_problems(rows, now=None):
    """🧩 Problems several students have right now: the teacher can explain one to everyone.
    Messages are grouped with their own words and code left out, so  jmup  and  Jump  count together."""
    now = time.time() if now is None else now
    groups = {}
    for r in rows:
        if r["last_error"] and r["active"] and now - r["active"] <= SAME_PROBLEM_SECONDS:
            text = re.sub(r"^Line \d+: ", "", r["last_error"])
            shape = next((kind for kind, pattern in SAME_PROBLEM_KINDS if re.search(pattern, text)),
                         re.sub(r"(?<!\w)'[^']*'|\"[^\"]*\"|\w+\([^)]*\)|\d+", "_", text))
            group = groups.setdefault(shape, {"text": text, "names": [], "line": ""})
            group["names"].append(r["name"])
            line = r.get("last_line", "")
            if not group["line"] and line and pixel.made_name_ok(line):      # it goes on the projector: no rude words
                group["line"] = line
    same = [g for g in groups.values() if len(g["names"]) >= 2]
    same.sort(key=lambda g: -len(g["names"]))
    return same[:3]


def pixel_play_at(entry):
    """Where a student really is: the first mission without its first star (the last one when all are done).
    Not pixel_frontier, which jumps to the end when the teacher opens every mission."""
    return next((i for i, k in enumerate(pixel.LEVEL_ORDER) if not (entry["solved"].get(k) or [False])[0]), len(pixel.LEVEL_ORDER) - 1)


def today_idea_view(entry=None):
    """📅 The teacher's idea for today (one chapter), or None. For a student, "me" says where they are:
    "behind" (it's ahead of them), "here", or "done" (with "show_off" if its build is still to do)."""
    t = pixel_class.get("today_idea")
    keys = [c["key"] for c in pixel.CHAPTERS]
    if not t or t.get("day") != pixel_day_name() or t.get("ch") not in keys:
        return None
    i = keys.index(t["ch"])
    ch, first = pixel.CHAPTERS[i], next(lv for lv in pixel.LEVELS if lv["chapter"] == i)
    view = {"ch": t["ch"], "icon": ch["icon"], "name": ch["name"], "learn": pixel.CHAPTER_LEARN[t["ch"]], "py": pixel.CHAPTER_PY[t["ch"]],
            "example": "\n".join(first["reference"].strip().split("\n")[:pixel.TODAY_IDEA_LINES]),
            "big": time.time() - t["at"] < pixel.TODAY_IDEA_BIG}
    if entry is not None:
        done = all((entry["solved"].get(lv["key"]) or [False])[0] for lv in pixel.LEVELS if lv["chapter"] == i)
        at = pixel.LEVEL_BY_KEY[pixel.LEVEL_ORDER[pixel_play_at(entry)]]["chapter"]
        view["me"] = "done" if done else "behind" if at < i else "here"
        view["show_off"] = done and t["ch"] in pixel.SHOW_OFF and t["ch"] not in entry.get("show_offs", [])
    return view


def kind_given(p):
    """💌 {friend's name: the kind word I gave them} for the friends I've high-fived."""
    out = {}
    for name in pixel_entry(p)["friends"]:
        them = next((q for q in players.values() if q.get("pixel") and q is not p and hang_name(q) == name), None)
        word = them and (pixel_entry(them).get("kind_words") or {}).get(p["id"])
        if word in pixel.KIND_WORDS:
            out[name] = word
    return out


def kind_word(p, to, word):
    """💌 Give a friend I've high-fived one kind word from the list ("" takes it back)."""
    if not isinstance(to, str) or to not in pixel_entry(p)["friends"] or word not in ("", *pixel.KIND_WORDS):
        return {"error": "bad"}
    them = next((q for q in players.values() if q.get("pixel") and q is not p and hang_name(q) == to), None)
    if not them:
        return {"error": "That friend isn't here any more."}
    words = pixel_entry(them).setdefault("kind_words", {})
    if word:
        words[p["id"]] = word
    else:
        words.pop(p["id"], None)
    pixel_save_soon()
    return {"ok": True, "kind_given": kind_given(p)}


# ---- 💌 Code postcards (pixel_postcards.py): a tiny program for a friend ---------------------------
def postcard_view(p):
    entry = pixel_entry(p)
    return {"on": not pixel_class.get("postcards_off"), "got": pixel_postcards.postcard_box(entry),
            "left": pixel_postcards.POSTCARD_DAY - pixel_postcards.postcard_sent_today(entry, pixel_day_name()),
            "coins": pixel_postcards.POSTCARD_COINS, "lines": pixel_postcards.POSTCARD_LINES, "starter": pixel_postcards.POSTCARD_STARTER,
            "chips": [c for c in pixel_postcards.postcard_chips(entry["solved"]) if (pixel_show_code(c) or (0, True))[1] is False]}     # only ones that pass the word check as they are


def postcard_post(p, data):
    """try: check a postcard and play it on the sender's own pal. send: to a friend. open: one that came. del: throw one away."""
    entry, do = pixel_entry(p), data.get("do")
    if pixel_class.get("postcards_off"):
        return {"error": "💌 Postcards are resting today."}
    if do in ("open", "del"):
        card = next((c for c in entry.get("postcards") or [] if c["id"] == data.get("card")), None)
        if not card:
            return {"error": "That postcard isn't here any more."}
        if do == "del":
            entry["postcards"].remove(card)
            pixel_save_soon()
            return {"ok": True, "postcards": postcard_view(p)}
        sender = players.get(card["from"])
        pal = pixel_pal(pixel_entry(sender)) if sender and sender.get("pixel") else pixel.PIP
        if not card["seen"]:
            card["seen"] = True
            pixel_save_soon()
        friend = bool(sender) and hang_name(sender) in entry["friends"]
        return {"ok": True, "by": card["by"], "code": card["code"], "pal": pal, "steps": pixel.perform(card["code"], pal)["steps"],
                "reply": hang_name(sender) if friend else None, "postcards": postcard_view(p)}
    if do not in ("try", "send"):
        return {"error": "bad"}
    if lesson_of(p):
        return {"error": "📚 It's lesson time! Finish your missions first."}
    out = pixel_postcards.postcard_check(data.get("code"), entry["solved"], pixel_show_code, pixel_room["words"])
    if "error" in out:
        return out
    if do == "try":
        return {"ok": True, "steps": out["steps"]}
    to = data.get("to")
    them = next((q for q in players.values() if q.get("pixel") and q is not p and hang_name(q) == to), None) if isinstance(to, str) and to in entry["friends"] else None
    if not them:
        return {"error": "Pick a friend first. A postcard can only go to a friend you have high-fived."}
    sent = pixel_postcards.postcard_send(entry, pixel_entry(them), out["code"], pixel_day_name(), time.time(), p["id"], hang_name(p))
    if "error" in sent:
        return sent
    coins = pixel_pay(p, pixel_postcards.POSTCARD_COINS, play=False) if sent["first"] else 0
    spot = pixel_room["here"].get(them["id"])
    if spot:
        room_event("postcard", loc=None, for_seat=spot["seat"], by=hang_name(p))      # 💌 their badge lights up straight away
    pixel_save_soon()
    return {"ok": True, "coins": coins, "to": to, "postcards": postcard_view(p)}


def postcard_teacher_list():
    """💌 Every postcard still kept, newest first, for the teacher."""
    rows = [{"to_id": q["id"], "to": q["name"], "card": c["id"], "from": players[c["from"]]["name"] if c["from"] in players else c["by"],
             "code": c["code"], "day": c["day"], "at": c["at"]}
            for q in players.values() if q.get("pixel") for c in q["pixel"].get("postcards") or []]
    return sorted(rows, key=lambda r: -r["at"])


def yearbook_row(q):
    """🎓 One student's page in the end of term yearbook and on their certificate."""
    entry = pixel_entry(q)
    won = magic_won(entry)
    belt = belt_view(entry)["have"]
    finished = [k for k in pixel.LEVEL_ORDER if (entry["solved"].get(k) or [False])[0]]
    shows = [c for c in [*(entry.get("free_shows") or []), entry.get("free_code") or ""] if c.strip()]
    code = max(shows, key=lambda c: c.count("\n")) if shows else max((entry["code"].get(k, "") for k in finished), key=lambda c: c.count("\n"), default="")
    kind = [{"word": pixel.KIND_WORDS[w], "by": players[pid]["name"]} for pid, w in (entry.get("kind_words") or {}).items()
            if w in pixel.KIND_WORDS and pid in players]
    return {"name": q["name"], "picture": pixel_picture(entry), "missions": len(finished), "of": len(pixel.LEVELS),
            "lines": pixel_lines(entry), "gems": sum(pixel_mastered(entry, k) for k in finished),
            "belt": pixel.BELTS[belt - 1]["icon"] + " " + pixel.BELTS[belt - 1]["name"] if belt else "",
            "chapters": [{"icon": c["icon"], "name": c["name"]} for c in pixel.CHAPTERS if c["key"] in won],
            "code": "\n".join(code.strip().split("\n")[:12]), "kind": kind, "week": yearbook_week(q, entry)}


def puzzle_week(days=7):
    """🧩 Who used Lines in order in the last 7 days, and how many shows: most first."""
    since = time.strftime("%Y-%m-%d", time.localtime(time.time() - (days - 1) * 86400))
    rows = []
    for q in team_kids():
        n = sum(c for d, c in (pixel_entry(q).get("order_days") or {}).items() if d >= since)
        if n:
            rows.append({"name": q["name"], "n": n})
    return sorted(rows, key=lambda r: (-r["n"], r["name"]))


def yearbook_week(q, entry, days=7):
    """📄 One student's week, for their weekly page: missions finished, helping, thank-yous, keys to practise."""
    since = time.strftime("%Y-%m-%d", time.localtime(time.time() - (days - 1) * 86400))
    before = time.strftime("%Y-%m-%d", time.localtime(time.time() - (2 * days - 1) * 86400))
    last_week = sum(1 for d in (entry.get("finished_on") or {}).values() if before <= d < since)
    done = [pixel.LEVEL_BY_KEY[k]["name"] for k, d in sorted((entry.get("finished_on") or {}).items(), key=lambda kd: kd[1])
            if d >= since and k in pixel.LEVEL_BY_KEY]
    helped = sum(1 for h in pixel_class.get("helps", []) if h["helper_id"] == q["id"] and h["day"] >= since)
    return {"since": since, "missions": done, "last_week": last_week, "helped": helped, "thanks": [t["word"] for t in (entry.get("thanks") or [])][-5:],
            "keys": entry.get("symbol_slow", [])}


def team_count(entry, what):
    """🏆 One student's count of something a team goal can count (pixel.TEAM_GOALS)."""
    if what == "missions":
        return sum(1 for k in pixel.LEVEL_ORDER if (entry["solved"].get(k) or [False])[0])
    return pixel_progress(entry)[what]


def team_kids():
    return [q for q in players.values() if q.get("pixel") and not q.get("admin")]


_team_seen = [0.0, None]          # (when, view): the class total is looked up at most once a second


def team_goal_view():
    """🏆 The teacher's class goal about learning: how far the class is since it was set. Reaching it
    pays everyone who added to it and keeps a cup. Counts only, no names."""
    g = pixel_class.get("team_goal")
    if not g or g["what"] not in pixel.TEAM_GOALS:
        return None
    if g.get("done") is None and time.time() - _team_seen[0] >= 1:
        added = {q["id"]: team_count(pixel_entry(q), g["what"]) - g["start"].get(q["id"], 0) for q in team_kids()}
        g["have"] = sum(max(0, n) for n in added.values())
        if g["have"] >= g["need"]:
            g["done"] = pixel_day_name()
            for q in team_kids():
                if added.get(q["id"], 0) > 0:
                    pixel_pay(q, pixel.TEAM_GOAL_COINS, play=False)
            pixel_class.setdefault("team_cups", []).append({"what": g["what"], "need": g["need"], "day": g["done"]})
            icon, words = pixel.TEAM_GOALS[g["what"]]
            pixel_feed_add(f"🏆 Class goal reached: {g['need']} {words} together! +{pixel.TEAM_GOAL_COINS} 🪙 for everyone who helped.")
            pixel_save_soon()
        _team_seen[0] = time.time()
    icon, words = pixel.TEAM_GOALS[g["what"]]
    return {"what": g["what"], "icon": icon, "words": words, "have": min(g.get("have", 0), g["need"]), "need": g["need"],
            "done": g.get("done") is not None, "cups": len(pixel_class.get("team_cups", [])), "coins": pixel.TEAM_GOAL_COINS}


def pixel_goal_view():
    """🎯 The teacher's class goal: a mission, and how many of today's students are past it. Counts only, no names."""
    key = pixel_class.get("goal")
    if key not in pixel.LEVEL_BY_KEY:
        return None
    at = pixel.LEVEL_ORDER.index(key)
    kids = [players[pid] for pid in (pixel_day().get("kids") or {}) if pid in players and players[pid].get("pixel")]
    done = sum(1 for q in kids if (pixel_entry(q)["solved"].get(key) or [False])[0] or pixel_play_at(pixel_entry(q)) > at)
    lv = pixel.LEVEL_BY_KEY[key]
    return {"key": key, "name": lv["name"], "icon": pixel.CHAPTERS[lv["chapter"]]["icon"], "number": at + 1, "done": done, "of": len(kids)}


def pixel_open_key(q, now=None):
    """The mission open on a student's screen now (their page says), or else their furthest open one."""
    now = time.time() if now is None else now
    entry, on = pixel_entry(q), pixel_online.get(q["id"])
    if on and now - on["seen"] <= ONLINE_GONE and on.get("mission") and pixel_is_open(entry, on["mission"]):
        return on["mission"]
    return pixel.LEVEL_ORDER[pixel_play_at(entry)]


def pixel_look(q, now=None):
    """👀 What the teacher needs walking over: the open mission, its job, the student's code from
    their last Show time there, and the hint and answer to hand."""
    now = time.time() if now is None else now
    entry = pixel_entry(q)
    on = pixel_online.get(q["id"])
    online = bool(on and now - on["seen"] <= ONLINE_GONE)
    key = pixel_open_key(q, now)
    at = pixel.LEVEL_ORDER.index(key)
    lv = pixel.LEVEL_BY_KEY[key]
    return {"name": q["name"], "mission": lv["name"], "number": at + 1, "of": len(pixel.LEVEL_ORDER),
            "chapter": pixel.CHAPTERS[lv["chapter"]]["name"], "icon": pixel.CHAPTERS[lv["chapter"]]["icon"],
            "job": lv["job"], "code": entry["code"].get(key, ""), "runs": entry["runs"].get(key, 0),
            "misses": entry["misses"].get(key, 0), "last_error": entry["last_error"],
            "last_on": "" if entry.get("last_key") in (None, key) or entry.get("last_key") not in pixel.LEVEL_BY_KEY
                       else pixel.LEVEL_BY_KEY[entry["last_key"]]["name"],
            "ago": int(now - entry["active"]) if entry["active"] else None,
            "hint": lv["hints"][0], "answer": lv["reference"],
            "online": online, "view": ONLINE_VIEWS.get(on["view"], "") if online else "",
            "picture": pixel_picture(entry)}


def pixel_ideas(entry):
    """📄 Each Python idea (pixel.CHAPTER_PY) in chapter order, for one student. "got": every mission
    with it finished, and a 💎 on one of them or a 🔁 Remember this? answered right. "learning": some
    finished. "": not started."""
    ideas, remember = {}, entry.get("remember") or {}
    for lv in pixel.LEVELS:
        ch = pixel.CHAPTERS[lv["chapter"]]["key"]
        row = ideas.setdefault(pixel.CHAPTER_PY[ch], {"idea": pixel.CHAPTER_PY[ch], "done": 0, "of": 0, "gems": 0, "remember": 0})
        row["of"] += 1
        row["done"] += bool((entry["solved"].get(lv["key"]) or [False])[0])
        row["gems"] += pixel_mastered(entry, lv["key"])
    for ch, (right, _asked) in remember.items():
        if pixel.CHAPTER_PY.get(ch) in ideas:
            ideas[pixel.CHAPTER_PY[ch]]["remember"] += right
    for row in ideas.values():
        row["state"] = ("got" if row["done"] == row["of"] and (row["gems"] or row["remember"]) else
                        "learning" if row["done"] else "")
    return list(ideas.values())


def pixel_book(q):
    """📘 One student's code book: every mission they've finished, chapter by chapter, with the code
    they wrote, the day, and how much of it they typed themselves. Missions finished before the book
    started (Dec 2 2026) have no day, and their code is the last code run there."""
    entry = pixel_entry(q)
    book, chapters, days = entry["book"], [], []
    for ci, ch in enumerate(pixel.CHAPTERS):
        rows = []
        for n, lv in enumerate(pixel.LEVELS, 1):
            key = lv["key"]
            if lv["chapter"] != ci or not (entry["solved"].get(key) or [False])[0]:
                continue
            page = book.get(key, {})
            done = page.get("done") or {"at": None, "code": entry["code"].get(key, ""), "typed": None}
            typed = done.get("typed") or []
            row = {"n": n, "name": lv["name"], "job": lv["job"], "at": done["at"], "code": done["code"],
                   "lines": pixel.code_lines(done["code"]), "own": bool(done["at"]) and not any(t is not None for t in typed),
                   "typed": [sum(t == step for t in typed) for step in (1, 2, 3)]}
            for what, ask in (("turn", lv["remix"][0]), ("fix", lv["fix"][0] if lv["fix"] else "")):
                if page.get(what):
                    row[what] = {"at": page[what]["at"], "code": page[what]["code"], "ask": ask}
                elif key in entry["remixed" if what == "turn" else "fixed"]:
                    row[what] = {"at": None, "code": "", "ask": ask}
            days += [x["at"] for x in (row, row.get("turn"), row.get("fix")) if x and x["at"]]
            rows.append(row)
        if rows:
            chapters.append({"name": ch["name"], "icon": ch["icon"], "missions": rows})
    done = sum(len(c["missions"]) for c in chapters)
    return {"name": q["name"], "picture": pixel_picture(entry), "done": done, "of": len(pixel.LEVELS),
            "ideas": pixel_ideas(entry), "belt": (lambda n: pixel.BELTS[n - 1]["icon"] + " " + pixel.BELTS[n - 1]["name"] if n else "")(belt_view(entry)["have"]), "gems": sum(pixel_mastered(entry, k) for k in pixel.LEVEL_ORDER),
            "lines": pixel_lines(entry), "memory": entry.get("memory", 0),
            "turns": sum(k in pixel.LEVEL_BY_KEY for k in entry["remixed"]),
            "fixes": sum(k in pixel.LEVEL_BY_KEY for k in entry["fixed"]),
            "first": min(days, default=None), "last": max(days, default=None), "chapters": chapters}


def pixel_overview():
    """The teacher's page and the projector: where everyone is, who's stuck,
    the party meter and the recent moments."""
    rows = []
    for q in players.values():
        if not q.get("pixel"):
            continue
        entry = pixel_entry(q)
        at = pixel_play_at(entry)             # where they really are, whatever the teacher opened
        key = pixel.LEVEL_ORDER[at]
        lv = pixel.LEVEL_BY_KEY[key]
        rows.append({"name": q["name"], "nick": entry.get("nick", ""), "level": key, "level_name": lv["name"], "at": at,
                     "chapter": pixel.CHAPTERS[lv["chapter"]]["name"], "stars": pixel_stars(entry),
                     "place": pixel_where_class(entry, at),
                     "drawings": len(entry["drawings"]), "misses": entry["misses"].get(key, 0),
                     "runs_here": entry["runs"].get(key, 0), "last_error": entry["last_error"], "last_line": entry.get("last_line", ""),
                     "turns": len(entry["remixed"]),
                     "fixes": len(entry["fixed"]),
                     "memory": entry.get("memory", 0), "mastered": sum(pixel_mastered(entry, k) for k in entry["solved"] if k in pixel.LEVEL_BY_KEY),
                     "belt": belt_icon(entry),
                     "quiz": pixel_quiz_teacher(entry), "grasp": pixel_grasp_row(entry),
                     "badges": len(entry["badges"]), "hang": not pixel_hang_needs(entry), "let_in": bool(entry.get("hang_let_in")), "move": bool(entry["move"]),
                     "arcade": {"open": arcade_open(entry), "let_in": arcade_of(entry)["let_in"], "games": len(arcade_of(entry)["games"]),
                                "posted": sum(1 for g in arcade_of(entry)["games"] if g.get("pub"))},
                     "free_show": bool((entry["free_code"] or "").strip() or entry["free_shows"]),
                     "jobs": sum(j["have"] >= j["need"] for j in day_jobs_view(entry)["list"]),
                     "chests": len(chests_today(entry)["open"]),
                     "active": entry["active"], "picture": pixel_picture(entry),
                     "pet": pet_row(entry) or (pet_public(entry["pets"][0]) if entry["pets"] else None)})
        on = pixel_online.get(q["id"])
        rows[-1]["online"] = bool(on and time.time() - on["seen"] <= ONLINE_GONE)
        gone = time.time() - on["seen"] if on else 0          # 📴 their page went quiet a little while ago (tab closed or hidden)
        rows[-1]["away"] = int(gone // 60) or 1 if ONLINE_GONE < gone <= AWAY_SHOWN else None
        rows[-1]["need"] = pixel_need(q, rows[-1])
        rows[-1]["lesson"] = lesson_of(q)
        rows[-1]["lesson_own"] = entry.get("lesson_need")      # 📚 their own number, or None for the class's
        rows[-1]["speed"], rows[-1]["speed_hint"] = entry.get("speed", ""), speed_hint(entry)     # 🧭
        rows[-1]["easy_read"] = bool(entry.get("easy_read"))     # 🔈
        rows[-1]["feel"] = checkin_today(entry)
        rows[-1]["bugs"] = len(entry.get("bugs", {}))
        rows[-1]["shut"] = hang_shut(entry)          # 🔓 Hang out buttons this student hasn't opened yet
        mine = power_touch(q)
        rows[-1]["power"] = {"bars": power_bars(mine), "sleepy": not mine["left"], "coded": mine["coded"], "in": q["id"] in pixel_room["here"]}
    rows.sort(key=lambda r: (r["at"], -r["misses"], r["name"].lower()))
    said = []
    for e in pixel_room["events"]:
        said += [e["text"]] if e["kind"] == "say" else [s["text"] for s in e["steps"] if s["do"] == "say"] if e["kind"] == "mymove" else []
    class_missions = [{"mid": m["mid"], "by": players[m["pid"]]["name"], "goal": m["goal"], "code": m["code"], "ok": m["ok"],
             "checks": [pixel.KID_CHECKS[c][0] for c in m["checks"]], "done": len(m["done"])}
            for m in kid_missions() if m["pid"] in players]
    ideas = {}                                     # 📄 how many students have each Python idea
    for q in players.values():
        if q.get("pixel") and not q.get("admin"):
            for row in pixel_ideas(pixel_entry(q)):
                tally = ideas.setdefault(row["idea"], {"idea": row["idea"], "got": 0, "learning": 0, "not": 0})
                tally[row["state"] or "not"] += 1
    return {"students": rows, "forgets": quiz_forgets(), "class_missions": class_missions, "asks_off": bool(pixel_class.get("asks_off")), "monster": monster_view(), "bug_day": bug_day_view(), "symbols": symbols_class(), "stuck": stuck_now(), "puzzle_week": puzzle_week(), "plan": lesson_plan(), "class_puzzle": class_puzzle_view(), "line_show": line_show_view(), "short_wall": short_wall_view(), "symbol_race": symbol_race_view(), "short_missions": short_wall_missions(),
            "helps": [{k: h[k] for k in ("helper", "helped", "mission", "day")} for h in pixel_class.get("helps", [])][-20:][::-1], "today_idea": today_idea_view(),
            "chapter_list": [{"key": c["key"], "icon": c["icon"], "name": c["name"]} for c in pixel.CHAPTERS], "museum_theme": pixel_class.get("museum_theme", ""), "ideas": list(ideas.values()), "missions": [{"key": k, "name": pixel.LEVEL_BY_KEY[k]["name"]} for k in pixel.LEVEL_ORDER],
            "strip": pixel_class_strip(rows), "same": pixel_same_problems(rows), "goal": pixel_goal_view(), "team_goal": team_goal_view(),
            "open": pixel_class.get("open", 0), "feed": pixel_feed[-12:],
            "room": {"open": pixel_room["open"], "words": pixel_room["words"], "here": [s["real"] for s in pixel_room["here"].values()],
                     "said": said[-8:], "game": game_brief(), "birthday": birthday_view(), "jobs": [" ".join(DAY_JOBS[k][:2]) for k in day_pick(day_order()[1])],
                     "chests": [[PLACE_WORDS[place], pixel.chest_job(place, day_order()[0])["job"], n] for place, n in chest_counts().items()
                                if place in hang_places()],
                     "open_houses": [openhouse_public(o) for o in pixel_room.get("openhouses", [])],
                     "people": {s["real"]: room_person(s) for s in pixel_room["here"].values()}},
            "meter": hang_view(), "stars": pixel_class_stars(), "placed": room_placed_counts(), "prop_pool": len(pixel_class.get("prop_pool", [])), "memory": not pixel_class.get("memory_off"),
            "lesson": (pixel_class.get("lesson") or {}).get("need", 0), "lesson_mins": (pixel_class.get("lesson") or {}).get("mins", 0), "power": pixel_class.get("power", "off"), "bolt_on": not pixel_class.get("bolt_off"), "checkin_on": not pixel_class.get("checkin_off"), "freeze": pixel_freeze["on"], "blocks_on": bool(pixel_class.get("blocks_on")), "checks_on": not pixel_class.get("checks_off"), "arcade_play_on": not pixel_class.get("arcade_play_off"), "arcade_ideas_on": bool(pixel_class.get("arcade_ideas_on")), "arcade_ai_ready": arcade_ai.ready(), "made_bugs": [{"id": m["id"], "by": m["by"], "lines": m["lines"], "fix": m["fix"], "bad": m["bad"], "caught": m["caught"],
                           "emoji": pixel_bugs.card(m["kind"])["emoji"]} for m in pixel_class.get("made_bugs", [])], "magic_on": not pixel_class.get("magic_off"), "shells_on": not pixel_class.get("shells_off"), "extras_on": bool(pixel_class.get("extras_on")), "postcards_on": not pixel_class.get("postcards_off"), "tabs_steps": not pixel_class.get("tabs_open"), "park": park_view(),
            "grasp_on": not pixel_class.get("grasp_off"), "grasp": pixel_grasp_class(),
            "mural": mural_teacher_view(), "museum": {"open": museum_open(), "count": len(museum_works())}}


# ---- 💻 The projector's board: everyone who is here, and their newest shows -------
# In memory only. It cheers and never shames: no errors, no misses and no tries that
# went wrong are sent, only that the code ran. A hidden name stays hidden.
pixel_shows = {"n": 0, "list": [], "ran": {}}     # list: the newest show of each student. ran: id -> the last time they pressed Show time!
SHOWS_KEPT = 16
SHOW_STEPS_MAX = 120
SHOW_STRING = re.compile(r"""#.*|f?"(?:[^"\\]|\\.)*"|f?'(?:[^'\\]|\\.)*'""")
# Every string and # note the missions teach with. Those are fine on the projector.
SHOW_KNOWN = {m for lv in pixel.LEVELS
              for text in (lv["reference"], *lv["hints"], *(line for line, _ in lv["coach"]), lv["remix"][2], (lv["fix"] or ("", ""))[1])
              for m in SHOW_STRING.findall(text)} | \
             {f'"{w}"' for w in (*pixel.ROOM_SAYS, *pixel.SCENES, *pixel.SOUNDS, *pixel.FRIENDS, *pixel.PROPS)}


def pixel_show_code(code):
    """(the code for the projector, whether any words were covered up), or None when it shouldn't go up.
    Words a student typed follow the Hang out's rule: they show only when the teacher lets students type
    their own. Until then they read "..." and the code around them still shows."""
    covered = False

    def words(m):
        nonlocal covered
        text = m.group()
        if text.replace("'", '"') in SHOW_KNOWN or text in SHOW_KNOWN or (pixel_room["words"] and pixel.made_name_ok(text)):
            return text
        covered = True
        return "# ..." if text[0] == "#" else '"..."'

    out = SHOW_STRING.sub(words, code)
    if not all(pixel.made_name_ok(line) for line in out.split("\n")):     # names of variables and functions
        return None
    return out, covered


def show_off_open(entry, key):
    """🏗️ The chapter key of a Show it off build they may do now: its chapter finished, or None."""
    if not isinstance(key, str) or key not in pixel.SHOW_OFF:
        return None
    keys = [lv["key"] for lv in pixel.LEVELS if pixel.CHAPTERS[lv["chapter"]]["key"] == key]
    return key if all((entry["solved"].get(k) or [False])[0] for k in keys) else None


def show_off_won(p, key, out):
    """🏗️ The first time a build uses its chapter's idea: coins and a line for the class. What it won, or None."""
    entry = pixel_entry(p)
    built = entry.setdefault("show_offs", [])
    if not key or out["error"] or not out["stars"][0] or key in built:
        return None
    built.append(key)
    coins = pixel_pay(p, pixel.SHOW_OFF_COINS, play=False)
    ch = next(c for c in pixel.CHAPTERS if c["key"] == key)
    pixel_feed_add(f"🏗️ {hang_name(p)} showed off {ch['icon']} {ch['name']}")
    return {"key": key, "coins": coins}


def friend_asks():
    """🙋 Open asks, the old ones dropped: [{"aid", "from", "to", "key", "at", "state", "no": [ids that said no], "told"}]."""
    now = time.time()
    asks = pixel_class.setdefault("asks", [])
    asks[:] = [a for a in asks if now - a["at"] <= pixel.ASK_FOR and a["state"] != "done"
               and not (a["state"] == "none" and a["told"])]      # in place: callers hold the list
    return asks


def friend_pick(p, key, skip=()):
    """🙋 Who to ask: an online classmate who finished this mission and isn't asked already; the one
    who has helped least today first."""
    busy = {a["to"] for a in friend_asks() if a["state"] in ("sent", "yes")}
    today = pixel_day_name()
    helped = {}
    for h in pixel_class.get("helps", []):
        if h["day"] == today:
            helped[h["helper_id"]] = helped.get(h["helper_id"], 0) + 1
    now = time.time()
    who = [q for q in players.values() if q.get("pixel") and q is not p and not q.get("admin") and q["id"] not in busy and q["id"] not in skip
           and (pixel_entry(q)["solved"].get(key) or [False])[0]
           and (pixel_online.get(q["id"]) or {}).get("seen", 0) >= now - ONLINE_GONE]
    random.shuffle(who)
    return min(who, key=lambda q: helped.get(q["id"], 0), default=None)


def friend_can_ask(p, key):
    entry = pixel_entry(p)
    return (not pixel_class.get("asks_off") and key in pixel.LEVEL_BY_KEY and entry["misses"].get(key, 0) >= pixel.ASK_AFTER
            and not any(a["from"] == p["id"] for a in friend_asks()) and friend_pick(p, key) is not None)


def friend_ask(p, data):
    """🙋 Ask, or (for the friend asked) say yes or no."""
    action, asks = data.get("action"), friend_asks()
    if action == "ask":
        key = data.get("key")
        if not friend_can_ask(p, key):
            return {"error": "Nobody can come right now. Try 💡 Help me, or put your hand up."}
        them = friend_pick(p, key)
        asks.append({"aid": "%08x" % random.getrandbits(32), "from": p["id"], "to": them["id"], "key": key,
                     "at": time.time(), "state": "sent", "no": [], "told": False})
        return {"ok": True}
    a = next((a for a in asks if a["aid"] == data.get("aid") and a["to"] == p["id"] and a["state"] == "sent"), None)
    if not a or action not in ("yes", "no"):
        return {"error": "That ask is over."}
    if action == "yes":
        a["state"] = "yes"
        return {"ok": True}
    a["no"].append(p["id"])                      # not now: Pixel Pals asks someone else, or tells the asker
    asker = players.get(a["from"])
    nxt = asker and friend_pick(asker, a["key"], skip=set(a["no"]))
    if nxt:
        a.update(to=nxt["id"], at=time.time())
    else:
        a.update(state="none", told=False)
    return {"ok": True}


def friend_ask_news(p):
    """🙋 What the rush ping tells this page: an ask for them to answer, and news of their own ask."""
    out = {}
    for a in friend_asks():
        if a["to"] == p["id"] and a["state"] == "sent" and "ask" not in out and a["from"] in players:
            out["ask"] = {"aid": a["aid"], "name": hang_name(players[a["from"]]), "mission": pixel.LEVEL_BY_KEY[a["key"]]["name"]}
        if a["from"] == p["id"] and a["state"] in ("yes", "none") and not a["told"]:
            a["told"] = True
            out["ask_news"] = (f"🙋 {hang_name(players[a['to']])} is coming to help you!" if a["state"] == "yes" and a["to"] in players
                               else "🙋 Nobody can come right now. Try 💡 Help me, or put your hand up.")
    return out


def friend_helped(p, key):
    """🤝 A win on a mission a friend said yes to helping with: thanks for the helper."""
    a = next((a for a in friend_asks() if a["from"] == p["id"] and a["key"] == key and a["state"] in ("sent", "yes")), None)
    if not a:
        return None
    a["state"], said_yes = "done", a["state"] == "yes"      # won before anyone said yes: the ask just ends
    helper = players.get(a["to"])
    if not said_yes or not helper:
        return None
    pixel_entry(helper)["helped"] = pixel_entry(helper).get("helped", 0) + 1
    pixel_pay(helper, pixel.ASK_COINS, play=False)
    helps = pixel_class.setdefault("helps", [])
    helps.append({"helper_id": helper["id"], "helper": helper["name"], "helped": p["name"], "mission": pixel.LEVEL_BY_KEY[key]["name"], "day": pixel_day_name(),
                  "helped_id": p["id"], "thanks": ""})
    del helps[:-50]
    pixel_feed_add(f"🤝 {hang_name(helper)} helped {hang_name(p)} with {pixel.LEVEL_BY_KEY[key]['name']}!")
    return hang_name(helper)


def bug_day_ok(key):
    """🐛 A Fix it that works for the whole class: one line has the bug, one line fixes it, 3+ lines to pick from."""
    return (key in pixel.FIXES and len(pixel.quiz_bug_lines(key)) == 1 and len(pixel.FIXES[key][1].split("\n")) >= 3
            and pixel.fix_lines(key)["answer"] != pixel.LEVEL_BY_KEY[key]["reference"])


def bug_day_pick():
    """🐛 The furthest Fix it at least half the class has finished (so it's an idea they've met), not one shown lately."""
    kids = [pixel_entry(q) for q in players.values() if q.get("pixel") and not q.get("admin")]
    kids = [e for e in kids if e["solved"]]
    ok = [k for k in pixel.LEVEL_ORDER if bug_day_ok(k)]
    met = [k for k in ok if kids and 2 * sum(1 for e in kids if (e["solved"].get(k) or [False])[0]) >= len(kids)]
    shown = pixel_class.get("bug_days_shown", [])
    pool = [k for k in met if k not in shown] or met or [k for k in ok[:6] if k not in shown] or ok[:6]
    return pool[-1]


def short_wall_answers(key):
    """⛳ The shortest different answers to one mission that still win when run again, shortest first."""
    lv, seen, out = pixel.LEVEL_BY_KEY[key], set(), []
    for q in players.values():
        if not q.get("pixel") or q.get("admin"):
            continue
        entry = pixel_entry(q)
        code = entry["code"].get(key, "")
        same = " ".join(code.split())
        if not (entry["solved"].get(key) or [False])[0] or not code.strip() or same in seen:
            continue
        run = pixel.run_level(lv, code, pixel.PIP)
        if run["error"] or not run["stars"][0]:
            continue
        seen.add(same)
        out.append({"code": code.strip("\n"), "lines": pixel.code_lines(code), "name": hang_name(q)})
    out.sort(key=lambda a: (a["lines"], len(a["code"])))
    return out[:pixel.SHORT_WALL_SHOW]


def short_wall_view():
    """⛳ For the projector and the teacher: names only after the teacher shows them."""
    w = pixel_class.get("short_wall")
    if not w:
        return None
    return {"name": pixel.LEVEL_BY_KEY[w["key"]]["name"], "pip": pixel.code_lines(pixel.LEVEL_BY_KEY[w["key"]]["reference"]),
            "reveal": w["reveal"], "answers": [dict(a, name=a["name"] if w["reveal"] else "") for a in w["answers"]]}


def short_wall_missions():
    """⛳ Missions 2 or more students have finished, for the teacher to pick from."""
    kids = [pixel_entry(q) for q in players.values() if q.get("pixel") and not q.get("admin")]
    return [{"key": k, "name": pixel.LEVEL_BY_KEY[k]["name"], "n": n} for k in pixel.LEVEL_ORDER
            if (n := sum(1 for e in kids if (e["solved"].get(k) or [False])[0])) >= 2]


def stuck_now():
    """🧭 The mission the most students here are stuck on right now (2+ misses on the mission they have
    open), if 2 or more are: for the teacher, with their names."""
    now, by = time.time(), {}
    for pid, on in pixel_online.items():
        q, key = players.get(pid), on.get("mission")
        if q and q.get("pixel") and not q.get("admin") and key and now - on["seen"] <= ONLINE_GONE \
                and pixel_entry(q)["misses"].get(key, 0) >= 2:
            by.setdefault(key, []).append(q["name"])
    if not by:
        return None
    key, names = max(by.items(), key=lambda kv: (len(kv[1]), -pixel.LEVEL_ORDER.index(kv[0])))
    if len(names) < 2:
        return None
    ch = pixel.CHAPTERS[pixel.LEVEL_BY_KEY[key]["chapter"]]
    return {"key": key, "name": pixel.LEVEL_BY_KEY[key]["name"], "names": sorted(names), "chapter": ch["key"],
            "chapter_name": f"{ch['icon']} {ch['name']}", "bug_ok": bug_day_ok(key)}


def lesson_plan():
    """🧭 For planning the next lesson: the chapter most students are on, how many are behind it, the
    mission most are stuck on (2+ misses, not finished, from saved work: not only who's here now) and
    the class's slowest key. None with no students yet, {"all_done": n} when they've all finished."""
    kids = team_kids()
    where, stuck = [], {}
    for q in kids:
        entry = pixel_entry(q)
        done = lambda k: (entry["solved"].get(k) or [False])[0]
        first = next((k for k in pixel.LEVEL_ORDER if not done(k)), None)
        if first:
            where.append(pixel.LEVEL_BY_KEY[first]["chapter"])
        for k, n in entry["misses"].items():
            if n >= 2 and k in pixel.LEVEL_BY_KEY and not done(k):
                stuck.setdefault(k, []).append(q["name"])
    if not where:      # every student has finished every mission: say so, not "No students yet"
        return {"all_done": len(kids)} if kids else None
    top = max(set(where), key=lambda c: (where.count(c), -c))
    ch = pixel.CHAPTERS[top]
    out = {"chapter": ch["key"], "chapter_name": f"{ch['icon']} {ch['name']}", "on": where.count(top), "of": len(kids),
           "behind": sum(1 for c in where if c < top), "stuck": None, "slow_key": (symbols_class() or [{"sym": ""}])[0]["sym"]}
    if stuck:
        key, names = max(stuck.items(), key=lambda kv: (len(kv[1]), -pixel.LEVEL_ORDER.index(kv[0])))
        if len(names) >= 2:
            sc = pixel.CHAPTERS[pixel.LEVEL_BY_KEY[key]["chapter"]]
            out["stuck"] = {"key": key, "name": pixel.LEVEL_BY_KEY[key]["name"], "count": len(names), "names": sorted(names),
                            "chapter": sc["key"], "chapter_name": f"{sc['icon']} {sc['name']}", "bug_ok": bug_day_ok(key)}
    return out


def bug_day_now():
    day = pixel_class.get("bug_day")
    if day and time.time() - day["at"] > pixel.BUG_DAY_FOR:
        pixel_class.pop("bug_day", None)
        day = None
    return day


def bug_day_view(p=None):
    """🐛 For the projector (counts, no names) or one student (their own vote)."""
    day = bug_day_now()
    if not day:
        return None
    key, code = day["key"], pixel.FIXES[day["key"]][1]
    out = {"bid": day["bid"], "title": pixel.FIXES[key][0], "code": code, "lines": len(code.split("\n")),
           "voted": len(day["votes"]), "reveal": day["reveal"]}
    if p:
        out["mine"] = day["votes"].get(p["id"])
    if day["reveal"]:
        fix = pixel.fix_lines(key)
        if not p:
            out["steps"] = day.get("steps", [])
        out.update(line=fix["line"], answer=fix["answer"], tip=pixel.FIXES[key][3],
                   counts=[sum(1 for v in day["votes"].values() if v == n) for n in range(1, out["lines"] + 1)])
    return out


def class_puzzle_now():
    cp = pixel_class.get("class_puzzle")
    if cp and time.time() - cp["at"] > pixel.CLASS_PUZZLE_FOR:
        pixel_class.pop("class_puzzle", None)
        cp = None
    return cp


def class_puzzle_view(p=None):
    """🧩 The class puzzle: the lines placed so far (with their indents) and the shuffled lines left.
    The projector gets how many picked each (no names); a student gets their own pick."""
    cp = class_puzzle_now()
    if not cp:
        return None
    lv, n = pixel.LEVEL_BY_KEY[cp["key"]], cp["n"]
    left = [i for i in cp["order"] if i >= n]
    out = {"cid": cp["cid"], "round": cp["round"], "name": lv["name"], "job": lv["job"], "placed": cp["lines"][:n],
           "tiles": [{"i": i, "text": cp["lines"][i].strip()} for i in left], "wrong": cp["wrong"], "done": not left,
           "voted": len(cp["votes"])}
    if p:
        out["mine"] = cp["votes"].get(p["id"])
    else:
        for t in out["tiles"]:
            t["votes"] = sum(1 for v in cp["votes"].values() if v == t["i"])
    return out


def class_puzzle_vote(p, data):
    """🧩 One student's pick for the next line (they can change it until the teacher places one)."""
    cp, pick = class_puzzle_now(), data.get("pick")
    if not cp or cp["cid"] != data.get("cid") or cp["round"] != data.get("round"):
        return {"error": "That round is over: look at the board."}
    if not isinstance(pick, int) or isinstance(pick, bool) or not cp["n"] <= pick < len(cp["lines"]):
        return {"error": "Pick a line."}
    cp["votes"][p["id"]] = pick
    return {"ok": True, "class_puzzle": class_puzzle_view(p)}


def class_puzzle_place():
    """🧩 The teacher places the line most picked. Right: it goes on the board. Wrong: it shakes and the
    class picks again. A line that reads the same as the right one counts as right."""
    cp = class_puzzle_now()
    if not cp:
        return {"error": "There's no class puzzle on."}
    n = cp["n"]
    picks = [v for v in cp["votes"].values() if v >= n]
    if not picks:
        return {"error": "Nobody has picked yet."}
    top = max(sorted(set(picks), key=cp["order"].index), key=picks.count)
    right = cp["lines"][top].strip() == cp["lines"][n].strip()
    cp["n"] += right
    cp["wrong"] = "" if right else cp["lines"][top].strip()
    cp["votes"], cp["round"] = {}, cp["round"] + 1
    return {"ok": True, "right": right, "class_puzzle": class_puzzle_view()}


def bug_day_vote(p, data):
    day, line = bug_day_now(), data.get("line")
    if not day or day["bid"] != data.get("bid") or day["reveal"]:
        return {"error": "Voting is over."}
    if not isinstance(line, int) or isinstance(line, bool) or not 1 <= line <= len(pixel.FIXES[day["key"]][1].split("\n")):
        return {"error": "Pick a line."}
    day["votes"][p["id"]] = line
    return {"ok": True, "bug_day": bug_day_view(p)}


def symbols_done(p, data):
    """⌨️ A finished warm-up: the kid's best, a few coins once a day, and the class's times per symbol."""
    hits, ms, misses = data.get("hits"), data.get("ms"), data.get("misses")
    if not (isinstance(hits, int) and 0 <= hits <= 200 and isinstance(ms, dict) and isinstance(misses, dict)
            and set(ms) | set(misses) <= set(pixel.SYMBOL_KEYS)):
        return {"error": "bad"}
    entry, today = pixel_entry(p), pixel_day_name()
    times = pixel_class.setdefault("symbol_ms", {})
    for sym, got in ms.items():
        got = [int(t) for t in got[:60] if isinstance(t, (int, float)) and not isinstance(t, bool) and 100 <= t <= 20000] if isinstance(got, list) else []
        times[sym] = (times.get(sym, []) + got)[-pixel.SYMBOL_KEEP:]
    missed = pixel_class.setdefault("symbol_miss", {})
    for sym, n in misses.items():
        if isinstance(n, int) and not isinstance(n, bool) and 0 < n <= 100:
            missed[sym] = missed.get(sym, 0) + n
    middle = {s: sorted(t)[len(t) // 2] for s, t in ms.items() if isinstance(t, list) and t and all(isinstance(x, (int, float)) for x in t)}
    slow = sorted(middle, key=lambda s: -middle[s])[:2] + [s for s in misses if s not in middle and isinstance(misses[s], int) and misses[s] > 0]
    entry["symbol_slow"] = slow[:3]                  # 📄 the keys this student is slowest at, for their weekly page
    out = {"ok": True, "best": max(entry.get("symbol_best", 0), hits), "new_best": hits > entry.get("symbol_best", 0)}
    entry["symbol_best"] = out["best"]
    if hits >= pixel.SYMBOL_PAID_AT and entry.get("symbol_day") != today:
        entry["symbol_day"] = today
        out["coins"] = pixel_pay(p, pixel.SYMBOL_COINS, play=False)
    pixel_save_soon()
    return out


# ---- 🐲 The Bug monster: the teacher lets it in, and every mission, Your turn or Fix it anyone finishes is a hit.
# One health bar for the whole class on the projector, no names. When it falls, everyone who hit it gets the prize.
# Kept in pixel_class["monster"], so a restart keeps it; it leaves by itself the next day.
MONSTER_PER_KID = 3         # hits it needs for each student here when it comes: more than Lesson time's usual 2
MONSTER_MIN = 6
MONSTER_PRIZE = 20          # 🪙 for every student who landed a hit
MONSTER_STAY = 5 * 60       # seconds the beaten monster stays up


def monster_now():
    m = pixel_class.get("monster")
    if m and (m["day"] != pixel_day_name() or (m["beaten"] and time.time() > m["beaten"] + MONSTER_STAY)):
        pixel_class.pop("monster", None)
        return None
    return m


def monster_start():
    now = time.time()
    here = sum(1 for pid, on in pixel_online.items() if now - on["seen"] <= ONLINE_GONE and pid in players and not players[pid].get("pixel", {}).get("admin"))
    pixel_class["monster"] = {"mid": "%08x" % random.getrandbits(32), "day": pixel_day_name(), "max": max(MONSTER_MIN, MONSTER_PER_KID * here),
                              "hits": 0, "by": {}, "beaten": 0}
    pixel_feed_add("🐲 A Bug monster is here! Every mission anyone finishes is a hit.")
    pixel_save_soon()


def monster_hit(p, rewards):
    """One hit from a mission, Your turn or Fix it. The last hit pays everyone who helped."""
    m = monster_now()
    if not m or m["beaten"]:
        return
    m["hits"] += 1
    m["by"][p["id"]] = m["by"].get(p["id"], 0) + 1
    rewards["monster"] = {"left": m["max"] - m["hits"]}
    if m["hits"] >= m["max"]:
        m["beaten"] = time.time()
        for pid in m["by"]:
            if pid in players and players[pid].get("pixel"):
                pixel_pay(players[pid], MONSTER_PRIZE, play=False)
                monster_prize_more(players[pid])
        pixel_feed_add(f"🎉 The class beat the Bug monster together! {MONSTER_PRIZE} 🪙 and a 🎟️ golden ticket for everyone who hit it.")


def monster_prize_more(p):
    """One more prize for each helper: 🎟️ a golden ticket."""
    pixel_tickets.ticket_give(pixel_entry(p), 1, "🐲 Bug monster")


def monster_view(p=None):
    """For the projector, the teacher and each page: how many hits to go. No names. `mine`: this student's own hits."""
    m = monster_now()
    if not m:
        return None
    view = {"mid": m["mid"], "max": m["max"], "left": m["max"] - m["hits"], "helpers": len(m["by"]), "beaten": bool(m["beaten"]), "prize": MONSTER_PRIZE}
    if p:
        view["mine"] = m["by"].get(p["id"], 0)
    return view


def symbol_race_now():
    race = pixel_class.get("symbol_race")
    if race and time.time() > race["until"] + pixel.SYMBOL_RACE_STAY:
        pixel_class.pop("symbol_race", None)
        race = None
    return race


def line_show_view():
    """🧪 The line the teacher is trying on the projector, and its answer: None when there isn't one."""
    show = pixel_class.get("line_show")
    if show and time.time() > show["until"]:
        pixel_class.pop("line_show", None)
        show = None
    return show and {k: show[k] for k in ("line", "said", "error", "value") if k in show}


def symbol_race_view():
    """⌨️ For the projector: the class total, how many are racing, and symbols nobody has typed yet. No names."""
    race = symbol_race_now()
    if not race:
        return None
    today, totals = pixel_day_name(), pixel_class.get("symbol_totals", {})       # 🏁 the class races itself
    before = [d for d in sorted(totals) if d != today]
    return {"left": max(0, round(race["until"] - time.time())), "total": sum(race["hits"].values()), "kids": len(race["hits"]),
            "missing": [s for s in pixel.SYMBOL_KEYS if not race["found"].get(s)],
            "last": totals[before[-1]] if before else 0, "best": max((totals[d] for d in before), default=0),
            "focus": race.get("focus", "") if time.time() < race.get("focus_until", 0) else "",
            "next_focus": (symbols_class() or [{"sym": ""}])[0]["sym"] if time.time() >= race["until"] else ""}


def symbol_race_hit(p, data):
    """⌨️ A racing page's running total and the symbols it typed since it last said."""
    race, hits, typed = symbol_race_now(), data.get("hits"), data.get("typed")
    if not race or race["rid"] != data.get("rid") or time.time() > race["until"] + 5:
        return {"error": "The race is over."}
    if not isinstance(hits, int) or isinstance(hits, bool) or not 0 <= hits <= 300 or not isinstance(typed, list):
        return {"error": "bad"}
    race["hits"][p["id"]] = max(hits, race["hits"].get(p["id"], 0))
    totals = pixel_class.setdefault("symbol_totals", {})          # 🏁 the best class total each day (the last 30 days)
    today = pixel_day_name()
    totals[today] = max(totals.get(today, 0), sum(race["hits"].values()))
    for old in sorted(totals)[:-30]:
        del totals[old]
    for sym in typed[:60]:
        if sym in pixel.SYMBOL_KEYS:
            race["found"][sym] = race["found"].get(sym, 0) + 1
    return {"ok": True, "total": sum(race["hits"].values())}


def symbols_class():
    """⌨️ For the teacher: each symbol's middle time and wrong keys, slowest first."""
    times, missed = pixel_class.get("symbol_ms", {}), pixel_class.get("symbol_miss", {})
    rows = [{"sym": s, "ms": sorted(times[s])[len(times[s]) // 2] if times.get(s) else None, "n": len(times.get(s, [])), "wrong": missed.get(s, 0)}
            for s in pixel.SYMBOL_KEYS]
    return sorted([r for r in rows if r["n"]], key=lambda r: -r["ms"])


def friend_thanks(p, word):
    """🙏 The student a friend just helped sends them one kind word from the list (never typed)."""
    if word not in pixel.KIND_WORDS:
        return {"error": "bad"}
    today = pixel_day_name()
    h = next((h for h in reversed(pixel_class.get("helps", [])) if h.get("helped_id") == p["id"] and h["day"] == today and not h.get("thanks")), None)
    helper = h and players.get(h["helper_id"])
    if not helper:
        return {"error": "There's nobody to thank right now."}
    h["thanks"] = word
    got = pixel_entry(helper).setdefault("thanks", [])
    got.append({"from": hang_name(p), "word": pixel.KIND_WORDS[word], "mission": h["mission"]})
    del got[:-20]
    pixel_save_soon()
    return {"ok": True, "to": hang_name(helper)}


def try_line(line, code=""):
    """🧪 One line of Python, tried on its own: what it shows, what the pal would do, or what's wrong.
    With the code in the box, a value is worked out after that code has run, so  count  shows what it held."""
    line = line.strip()
    code = code.rstrip()
    m = re.fullmatch(r"(?:list\()?range\((\d+)(?:,\s*(\d+))?\)\)?", line)     # 🔢 the numbers a range gives a for loop
    if m and line.count("(") == line.count(")"):
        start, stop = (int(m[1]), int(m[2])) if m[2] else (0, int(m[1]))
        nums = list(range(start, min(stop, start + 21)))
        if not nums:
            return {"ok": True, "said": "No numbers at all: a for loop with this would do nothing."}
        shown = ", ".join(map(str, nums[:20])) + (", …" if len(nums) > 20 else "")
        return {"ok": True, "said": f"{shown}   (a for loop visits these, one at a time)", "value": True}
    if code and not line.endswith(":"):
        alone, got = pixel.perform(code), pixel.perform(f"{code}\nsay({line})")
        last = got["steps"][-1] if got["steps"] else {}
        if not alone["error"] and not got["error"] and len(got["steps"]) == len(alone["steps"]) + 1 \
                and last.get("do") == "say" and last.get("line") == code.count("\n") + 2:
            return {"ok": True, "said": last["text"], "value": True, "after": True}
    if line.endswith(":"):
        return {"ok": True, "said": "A line ending in : needs lines pushed in under it. Try it in your code."}
    shown = pixel.perform(f"say({line})")          # a value: what it is
    if not shown["error"] and len(shown["steps"]) == 1 and shown["steps"][0]["do"] == "say":
        return {"ok": True, "said": shown["steps"][-1]["text"], "value": True}
    out = pixel.perform(line)
    if out["error"]:
        error = shown["error"] if shown["error"] and "on its own" in out["error"] else out["error"]
        return {"ok": True, "error": re.sub(r"^Line 1: ", "", error)}
    said = [st["text"] for st in out["steps"] if st["do"] == "say"]
    if said:
        return {"ok": True, "said": " / ".join(said)}
    if out["steps"]:
        return {"ok": True, "said": "Your pal would: " + ", ".join(dict.fromkeys(st["do"] for st in out["steps"])) + "."}
    return {"ok": True, "said": "✔ That line works. It doesn't show anything by itself."}


def kid_missions():
    return pixel_class.setdefault("kid_missions", [])


def kid_missions_view(p):
    """✍️ What a student sees: the class's approved missions by others, and their own with how they're doing."""
    if not pixel.KID_MISSIONS_ON:
        return {"list": [], "off": True}
    rows = []
    for m in kid_missions():
        maker = players.get(m["pid"])
        mine = m["pid"] == p["id"]
        if not (mine or m["ok"]) or not maker:
            continue
        rows.append({"mid": m["mid"], "goal": m["goal"], "checks": [pixel.KID_CHECKS[c][0] for c in m["checks"]],
                     "by": hang_name(maker), "mine": mine, "ok": m["ok"], "done": p["id"] in m["done"], "solvers": len(m["done"]) if mine else None})
    return {"list": rows, "checks": {k: v[0] for k, v in pixel.KID_CHECKS.items()}, "max": pixel.KID_MISSION_MAX,
            "goal_max": pixel.KID_GOAL_MAX, "coins": pixel.KID_SOLVE_COINS}


def kid_mission_new(p, data):
    if not pixel.KID_MISSIONS_ON:
        return {"error": "Class missions are turned off."}
    """✍️ A student turns their Free stage show into a mission for the class. Pip runs it first."""
    entry = pixel_entry(p)
    if not pixel_free_open(entry):
        return {"error": "🔒 The Free stage opens with My Move."}
    goal, checks, code = data.get("goal"), data.get("checks"), code_in(data)[:pixel.MAX_CODE]
    goal = " ".join(goal.split())[:pixel.KID_GOAL_MAX] if isinstance(goal, str) else ""
    if len(goal) < 5:
        return {"error": "Write what the mission asks, like: Make your pal jump and say hi."}
    if not pixel.made_name_ok(goal):
        return {"error": "Pip can't use those words. Try other words for your mission."}
    if not isinstance(checks, list) or not 1 <= len(set(checks)) <= 3 or not all(c in pixel.KID_CHECKS for c in checks):
        return {"error": "Pick 1, 2 or 3 things Pip should check."}
    checks = list(dict.fromkeys(checks))
    if sum(1 for m in kid_missions() if m["pid"] == p["id"]) >= pixel.KID_MISSION_MAX:
        return {"error": f"You have {pixel.KID_MISSION_MAX} class missions already. Ask your teacher to take one off first."}
    lv = dict(pixel.FREE, commands=pixel.free_commands(pixel.LEVEL_ORDER[pixel_frontier(entry)]), setup=pixel.free_setup(pixel_stars(entry)),
              goals=[(pixel.KID_CHECKS[c][0], pixel.KID_CHECKS[c][1], None) for c in checks])
    out = pixel.run_level(lv, code, pixel_pal(entry), seed=1)
    if out["error"] or not all(out["stars"]):
        missed = [pixel.KID_CHECKS[c][0] for c, got in zip(checks, out["stars"]) if not got]
        return {"error": "Your own code has to do it first. " + (f"Pip didn't see: {missed[0]}." if missed and not out["error"] else "Press Show time! and fix it first.")}
    kid_missions().append({"mid": "%08x" % random.getrandbits(32), "pid": p["id"], "goal": goal, "checks": checks, "code": code,
                            "ok": False, "at": int(time.time()), "done": []})
    pixel_save_soon()
    return {"ok": True, "class_missions": kid_missions_view(p)}


def kid_mission_open(p, mid):
    """The approved class mission with this id that this student may play (not their own), or None."""
    return next((m for m in kid_missions() if m["mid"] == mid and m["ok"] and m["pid"] != p["id"]), None) if isinstance(mid, str) and pixel.KID_MISSIONS_ON else None


def kid_mission_won(p, m, out):
    """✍️ A classmate's mission finished for the first time: coins for both. What it won, or None."""
    if not m or out["error"] or not all(out["stars"]) or p["id"] in m["done"]:
        return None
    m["done"].append(p["id"])
    coins = pixel_pay(p, pixel.KID_SOLVE_COINS, play=False)
    maker = players.get(m["pid"])
    if maker:
        pixel_pay(maker, pixel.KID_MAKER_COINS, play=False)
        pixel_feed_add(f"✍️ {hang_name(p)} finished {maker['name']}'s class mission!")
    return {"mid": m["mid"], "coins": coins}


def pixel_show_add(p, key, code, out, rewards, show_off=None):
    """Remember that a student pressed Show time!, and keep the show if it worked."""
    pixel_shows["n"] += 1
    stars = sum(map(bool, out["stars"])) if key != "free" else 0
    worked = not out["error"] and (key == "free" or out["stars"][0])
    what = "free" if key == "free" else "first" if rewards.get("first") else "fix" if rewards.get("fixed") else "turn" if rewards.get("remixed") else "again"
    pixel_shows["ran"][p["id"]] = {"n": pixel_shows["n"], "stars": stars if worked else 0, "what": what if worked else ""}
    shown = pixel_show_code(code[:pixel.MAX_CODE]) if worked and out["steps"] else None
    if not shown:
        return
    text, covered = shown
    steps = [dict(s) for s in out["steps"][:SHOW_STEPS_MAX]
             if "text" not in s or s["text"] in pixel.ROOM_SAYS
             or (pixel_room["words"] or not covered) and pixel.made_name_ok(str(s["text"]))]
    pixel_shows["list"] = [s for s in pixel_shows["list"] if s["pid"] != p["id"]][-(SHOWS_KEPT - 1):]
    pixel_shows["list"].append({"n": pixel_shows["n"], "pid": p["id"], "what": what, "stars": stars, "code": text.rstrip(), "steps": steps,
                                "mission": (f"Show it off: {next(c['name'] for c in pixel.CHAPTERS if c['key'] == show_off)}" if show_off else pixel.FREE["name"])
                                if key == "free" else pixel.LEVEL_BY_KEY[key]["name"],
                                "icon": "🏗️" if show_off else "🎬" if key == "free" else pixel.CHAPTERS[pixel.LEVEL_BY_KEY[key]["chapter"]]["icon"],
                                "pal": room_compact(pixel_pal(pixel_entry(p)))})


def pixel_class_board(after, have):
    """Everyone coding on Pixel Pals right now, the class's way through the chapters, and shows newer than `after`.
    `have` is the pal pictures the projector holds already, so each one travels once."""
    now, day, kids, pals, bakers = time.time(), pixel_day(), [], {}, []

    def who(pid):                   # a player id works as a login, so it never travels
        return hashlib.sha1(pid.encode()).hexdigest()[:12]

    for q in players.values():
        if not q.get("pixel"):
            continue
        on, spot = pixel_online.get(q["id"]), pixel_room["here"].get(q["id"])
        online = bool(on and now - on["seen"] <= ONLINE_GONE)
        if not online and not spot:
            continue
        entry = pixel_entry(q)
        view = on["view"] if online and on["view"] else "hang" if spot else "draw"
        if view == "bake":                  # 🎂 on the Bake tab: their own box, with the newest cake they baked
            bakers.append(cake_baker(q, who(q["id"])))
            continue
        if view != "stage":                 # the projector board is the live coding floor, not everyone merely online
            continue
        key = pixel_open_key(q, now)
        lv = pixel.LEVEL_BY_KEY[key]
        chapter = [x["key"] for x in pixel.LEVELS if x["chapter"] == lv["chapter"]]
        free = view == "stage" and bool(online and on.get("free"))
        pal = room_compact(pixel_pal(entry))
        look = hashlib.sha1(json.dumps(pal).encode()).hexdigest()[:10]
        if look not in have:
            pals[look] = pal
        ran = pixel_shows["ran"].get(q["id"])
        today = (day.get("kids") or {}).get(q["id"]) or {}
        kids.append({"who": who(q["id"]), "name": hang_name(q), "look": look, "view": view, "seat": spot["seat"] if spot else None,
                     "mission": pixel.FREE["name"] if free else lv["name"], "icon": "🎬" if free else pixel.CHAPTERS[lv["chapter"]]["icon"],
                     "chapter": None if free else [bool((entry["solved"].get(k) or [False])[0]) for k in chapter],
                     "here": None if free else chapter.index(key),
                     "py": None if free else pixel.CHAPTER_PY[pixel.CHAPTERS[lv["chapter"]]["key"]],
                     "lines": [on.get("lines", 0), pixel.code_lines(lv["reference"])] if view == "stage" and online and not free else None,
                     "at": pixel.LEVEL_BY_KEY[pixel.LEVEL_ORDER[pixel_play_at(entry)]]["chapter"],
                     "all": pixel_firsts(entry) == len(pixel.LEVEL_ORDER),
                     "level": pixel_level_view(entry)["level"],
                     "stars": today.get("stars", 0), "missions": today.get("missions", 0),
                     "ran": ran})
    kids.sort(key=lambda k: (k["name"].lower(), k["who"]))       # always the same order, so it's never a ranking
    shows = [{k: v for k, v in s.items() if k != "pid"} | {"name": hang_name(players[s["pid"]]), "who": who(s["pid"])}
             for s in pixel_shows["list"] if s["n"] > after and s["pid"] in players]
    bakers.sort(key=lambda k: (k["name"].lower(), k["who"]))
    return {"n": pixel_shows["n"], "kids": kids, "pals": pals, "shows": shows, "bakers": bakers,
            "chapters": [{"icon": ch["icon"], "short": pixel.CHAPTER_SHORT.get(ch["key"], ch["name"]), "py": pixel.CHAPTER_PY[ch["key"]]} for ch in pixel.CHAPTERS],
            "today": {k: day.get(k, 0) for k in ("missions", "stars", "squashed", "turns", "fixes", "memory", "mastered", "lines")}}


def class_photo():
    """Lines everyone outside up in the Park, in name order, then they pick poses before the flash."""
    here = sorted((s for s in pixel_room["here"].values() if not s["loc"]), key=lambda s: s["name"].lower())
    if not here:
        return
    photo_line_up(here, pixel.PLACE_W // 2)
    photo_begin(here, pixel.PLACE_W // 2, "", announce=False)
    room_event("photo", loc=0, count=len(here), x=pixel.PLACE_W // 2, seconds=PHOTO_READY_SECONDS)      # this one says "get ready"


# 📸 A class photo the kids take themselves: anyone outside presses 📸 Class photo, friends tap
# Get in the photo and line up, everyone picks a pose, and when the countdown ends every screen
# flashes. The teacher's 📸 Class photo does the same, with everyone outside already in it.
PHOTO_READY_SECONDS = 15
PHOTO_HOLD_SECONDS = 6           # the poses stay a moment after the flash
PHOTO_GAP_SECONDS = 30           # the camera rests between one kids' photo and the next


def photo_line_up(spots, middle):
    """Up to three rows, back to front, in the order given, standing round `middle`."""
    per_row = max(4, math.ceil(len(spots) / 3))
    depth = {1: (.5,), 2: (.3, .75), 3: (.15, .5, .85)}[math.ceil(len(spots) / per_row)]      # one row stands in the middle
    for i, spot in enumerate(spots):
        row, col = divmod(i, per_row)
        in_row = min(per_row, len(spots) - row * per_row)
        spot.update(x=round(middle + (col - (in_row - 1) / 2) * min(56, 280 / max(1, per_row - 1))), y=depth[row], rest=None)
        spot.pop("bite", None)
        room_event("go", seat=spot["seat"], x=spot["x"], y=spot["y"])


def photo_people(photo):
    """Who is in the photo and still outside, in the order they got in."""
    by_seat = {s["seat"]: s for s in pixel_room["here"].values() if not s["loc"]}
    return [by_seat[seat] for seat in photo["who"] if seat in by_seat]


def photo_clear():
    """The photo is over: every pose goes."""
    for spot in pixel_room["here"].values():
        spot.pop("pose", None)
    if pixel_room.get("photo"):
        room_event("pose", loc=0, clear=True)
    pixel_room["photo"] = None


def photo_begin(spots, middle, by_name, announce=True):
    photo_clear()
    pixel_room["photo"] = {"middle": middle, "by": by_name, "who": [s["seat"] for s in spots],
                           "phase": "ready", "snap": time.time() + PHOTO_READY_SECONDS, "until": 0}
    if announce:
        room_event("photo", loc=0, style="ready", x=middle, by_name=by_name, seconds=PHOTO_READY_SECONDS)


def photo_tick(now):
    photo = pixel_room.get("photo")
    if not photo:
        return
    if photo["phase"] == "ready" and now >= photo["snap"]:
        people = photo_people(photo)
        if not people:
            photo_clear()
            return
        photo.update(phase="snap", until=now + PHOTO_HOLD_SECONDS)
        photo_offer("snap", f"📸 Our class photo · {photo_day()}", x=photo["middle"],
                    who=[s["seat"] for s in people], count=len(people))
    elif photo["phase"] == "snap" and now >= photo["until"]:
        photo_clear()
        pixel_room["photo_last"] = now


def photo_view(spot):
    photo = pixel_room.get("photo")
    if not photo or photo["phase"] != "ready":
        return None
    return {"by": photo["by"], "left": max(0, round(photo["snap"] - time.time(), 1)), "count": len(photo_people(photo)),
            "in": bool(spot and spot["seat"] in photo["who"]), "pose": spot.get("pose") if spot else None}


def room_photo(p, spot, data):
    room, now, do = pixel_room, time.time(), data.get("do")
    photo = room.get("photo")
    if do == "start":
        if spot["loc"]:
            return {"error": "Go outside first, then take the photo!"}
        if room.get("game") and room["game"]["phase"] != "results":
            return {"error": "A game is on right now. Take the photo after the game."}
        if room.get("wedding") or room.get("birthday"):
            return {"error": "A party is on right now. Take the photo after it."}
        if photo:
            return {"error": "A class photo is happening! Tap 📸 Get in the photo."}
        wait = room.get("photo_last", 0) + PHOTO_GAP_SECONDS - now
        if wait > 0 and not no_wait(p):
            return {"error": f"The camera needs a little rest. Try again in {math.ceil(wait)} seconds."}
        places = hang_places()
        middle = max(0, min(len(places) - 1, int(spot["x"]) // pixel.PLACE_W)) * pixel.PLACE_W + pixel.PLACE_W // 2
        photo_line_up([spot], middle)
        photo_begin([spot], middle, spot["name"])
        return {"ok": True, "seconds": PHOTO_READY_SECONDS}
    if not photo or photo["phase"] != "ready":
        return {"error": "That photo was already taken! Press 📸 Class photo to take a new one."}
    if do == "join":
        if spot["loc"]:
            return {"error": "Go outside to be in the photo!"}
        if spot["seat"] not in photo["who"]:
            photo["who"].append(spot["seat"])
            photo_line_up(photo_people(photo), photo["middle"])
        return {"ok": True}
    if do == "pose":
        if spot["seat"] not in photo["who"]:
            return {"error": "Tap 📸 Get in the photo first!"}
        if data.get("name") not in pixel.PHOTO_POSES:
            return {"error": "bad"}
        spot["pose"] = data["name"]
        room_event("pose", seat=spot["seat"], name=data["name"])
        return {"ok": True}
    return {"error": "bad"}


def game_brief():
    """The game on now, in a few words for the teacher."""
    game = pixel_room.get("game")
    if not game or game["phase"] == "results":
        return None
    return {"kind": game["kind"], "phase": game["phase"], "count": len(game["joined"]), "left": max(0, round(game["until"] - time.time()))}


def pixel_teacher(data):
    action = data.get("action")
    if action == "mural_clear":
        mural_clear()
        return {"ok": True}
    if action == "mural_remove":
        pid = data.get("id")
        if not isinstance(pid, str):
            return {"error": "Pick a student first."}
        return {"ok": True, "removed": mural_remove(pid)}
    if action == "room":
        room_set(data.get("on"))
        return {"ok": True}
    if action == "made_list":             # ✏️ things with a name a student typed, newest first
        out = []
        for q in players.values():
            entry = q.get("pixel")
            things = (entry or {}).get("made", []) + (entry or {}).get("mywear", [])
            have = {t.get("draw") for t in things}
            for t in things + [d for d in (entry or {}).get("designs", []) if d["key"] not in have]:     # and drawings with none left
                kind = t.get("kind") or t.get("slot")
                if kind in pixel.MADE_KINDS and t["name"] not in pixel.MADE_NAMES[kind] and t["name"] != pixel.MADE_KINDS[kind]["name"]:
                    out.append({"id": q["id"], "student": q["name"], "key": t["key"], "name": t["name"], "by": t.get("by", ""),
                                "icon": pixel.MADE_KINDS[kind]["icon"]})
        cards = [{"id": q["id"], "student": q["name"], "card": q["pixel"]["card"], "hid": bool(q["pixel"].get("hide_name"))}
                 for q in players.values() if (q.get("pixel") or {}).get("card")]          # 🗂️
        return {"ok": True, "things": out[::-1], "cards": cards}
    if action == "card_clear":            # 🗂️ a card that isn't kind: gone, and the student can make a new one
        q = players.get(data.get("id")) if isinstance(data.get("id"), str) else None
        if not q or not (q.get("pixel") or {}).get("card"):
            return {"error": "That card isn't there any more."}
        entry = pixel_entry(q)
        entry["card"], entry["card_code"] = None, ""
        spot = pixel_room["here"].get(q["id"])
        if spot:
            spot["card"] = None
            room_event("card", seat=spot["seat"], card=None)
        pixel_save_soon()
        return {"ok": True}
    if action == "made_rename":           # a new name, or "" to hide it (the thing is just called "Toy")
        q = players.get(data.get("id")) if isinstance(data.get("id"), str) else None
        t = q and q.get("pixel") and (made_any(pixel_entry(q), data.get("thing")) or design_of(pixel_entry(q), data.get("thing")))
        kind = t and (t.get("kind") or t.get("slot"))
        if not t or kind not in pixel.MADE_KINDS:
            return {"error": "That thing isn't there any more."}
        name = pixel.made_name(data.get("name")) or pixel.MADE_KINDS[kind]["name"]
        made_set_name(q, t, name)
        return {"ok": True, "name": name}
    if action == "museum_list":
        return {"ok": True, "open": museum_open(), "works": museum_teacher_list(), "paint": paint_kit()}
    if action == "museum_remove":
        return {"ok": True, "removed": museum_remove(data.get("painting"))}      # not "key": that is the admin key
    if action == "arcade_let_in":      # 🕹️ open the Arcade for one student before their missions are done
        kids = [q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not kids:
            return {"error": "No student with that name."}
        for q in kids:
            arcade_of(pixel_entry(q))["let_in"] = bool(data.get("on"))
        arcade_changed()
        return {"ok": True}
    if action == "arcade_list":        # every posted game, with whose it is and its code
        rows = []
        for q in players.values():
            if q.get("pixel"):
                for g in (q["pixel"].get("arcade") or {}).get("games", []):
                    if g.get("pub"):
                        rows.append(dict(arcade_row(q, g), by=q["name"], code=g["pub"]["code"],
                                         scores=[{"name": (players.get(r["pid"]) or {}).get("name", r["name"]), "score": r["score"], "pid": r["pid"]}
                                                 for r in g["pub"]["scores"]]))
                    else:               # 🛠️ one still being made: only the teacher sees these
                        rows.append({"gid": g["gid"], "title": g["title"] or "Untitled game", "by": q["name"], "draft": True,
                                     "code": g["code"], "at": g["at"]})
        rows.sort(key=lambda r: (bool(r.get("draft")), -r["at"]))
        return {"ok": True, "games": rows}
    if action == "arcade_remove":      # 🗑️ out of the Arcade. The maker keeps the game in My games
        q, g = arcade_find(data.get("gid"))
        if not g or not g.get("pub"):
            return {"error": "That game isn't in the Arcade any more."}
        g.pop("pub", None)
        if pixel_arcade_show["game"] and pixel_arcade_show["game"]["gid"] == g["gid"]:
            pixel_arcade_show["game"] = None
        arcade_changed()
        return {"ok": True}
    if action == "arcade_score_remove":    # ✕ a score that can't be right (scores come from the player's own browser)
        q, g = arcade_find(data.get("gid"))
        if not g or not g.get("pub"):
            return {"error": "That game isn't in the Arcade any more."}
        table = g["pub"]["scores"]
        table[:] = [r for r in table if r["pid"] != data.get("pid")]
        pixel_save_soon()
        arcade_changed()
        return {"ok": True}
    if action == "arcade_big":         # 🎬 a posted game, playable on the projector
        q, g = arcade_find(data.get("gid"))
        if not g or not g.get("pub"):
            return {"error": "That game isn't in the Arcade any more."}
        pixel_arcade_show["n"] += 1
        pixel_arcade_show["game"] = {"show_id": pixel_arcade_show["n"], "gid": g["gid"]}
        return {"ok": True}
    if action == "prop_pool_clear":     # the look-alikes made from students' disguises
        pixel_class["prop_pool"] = []
        pixel_save_soon()
        return {"ok": True}
    if action == "placed_clear":
        who = data.get("name")
        room_unplace(lambda r: who is None or r["by"] == who)
        tree_unhang(lambda r: who is None or players.get(r["owner"], {}).get("name") == who)
        return {"ok": True}
    if action == "today_idea":         # 📅 today's idea: one chapter, big on the projector for 5 minutes ("" for none)
        ch = data.get("ch")
        if ch in (None, ""):
            pixel_class.pop("today_idea", None)
            return {"ok": True, "today_idea": None}
        if ch not in {c["key"] for c in pixel.CHAPTERS}:
            return {"error": "Pick a chapter."}
        pixel_class["today_idea"] = {"ch": ch, "day": pixel_day_name(), "at": time.time()}
        view = today_idea_view()
        pixel_feed_add(f"📅 Today's idea: {view['icon']} {view['name']}! {view['learn']}")
        pixel_save_soon()
        return {"ok": True, "today_idea": view}
    if action == "bug_day":            # 🐛 Bug of the day on the projector: start, show the answer, or end
        do = data.get("do")
        if do == "start":
            key = data.get("mission") if bug_day_ok(data.get("mission")) else bug_day_pick()     # 🧭 a mission the class is stuck on, or Pixel Pals picks
            pixel_class["bug_day"] = {"bid": "%08x" % random.getrandbits(32), "key": key, "at": time.time(), "votes": {}, "reveal": False}
            pixel_class["bug_days_shown"] = (pixel_class.get("bug_days_shown", []) + [key])[-pixel.BUG_DAY_KEEP:]
        elif do == "reveal" and bug_day_now():
            day = pixel_class["bug_day"]
            day["reveal"] = True
            fix, bad = pixel.fix_lines(day["key"]), pixel.FIXES[day["key"]][1].split("\n")
            bad[fix["line"] - 1] = fix["answer"]          # 🎬 the same program with that one line fixed, for the projector to play
            day["steps"] = pixel.run_level(pixel.LEVEL_BY_KEY[day["key"]], "\n".join(bad), pixel.PIP)["steps"]
        elif do == "end":
            pixel_class.pop("bug_day", None)
        else:
            return {"error": "bad"}
        pixel_save_soon()
        return {"ok": True, "bug_day": bug_day_view()}
    if action == "monster":            # 🐲 the Bug monster comes (or goes)
        if data.get("do") == "start":
            monster_start()
        elif data.get("do") == "end":
            pixel_class.pop("monster", None)
        else:
            return {"error": "bad"}
        return {"ok": True, "monster": monster_view()}
    if action == "symbol_race":        # ⌨️ a one-minute Symbol warm-up for everyone at once
        if data.get("do") == "start":
            now = time.time()
            slow = symbols_class()            # 🎯 the class's slowest key first, all together
            pixel_class["symbol_race"] = {"rid": "%08x" % random.getrandbits(32), "until": now + pixel.SYMBOL_RACE_SECONDS, "hits": {}, "found": {},
                                          "focus": slow[0]["sym"] if slow else "", "focus_until": now + pixel.SYMBOL_RACE_FOCUS}
        elif data.get("do") == "end":
            pixel_class.pop("symbol_race", None)
        else:
            return {"error": "bad"}
        return {"ok": True, "symbol_race": symbol_race_view()}
    if action == "class_puzzle":       # 🧩 one mission's lines, shuffled, for the whole class to put in order
        do = data.get("do")
        if do == "start":
            lv = pixel.LEVEL_BY_KEY.get(data.get("mission"))
            lines = [l for l in lv["reference"].split("\n") if l.strip()] if lv else []
            if len(lines) < 2:
                return {"error": "Pick a mission with 2 lines or more."}
            order = list(range(len(lines)))
            while order == sorted(order):
                random.shuffle(order)
            pixel_class["class_puzzle"] = {"cid": "%08x" % random.getrandbits(32), "key": lv["key"], "lines": lines, "order": order,
                                           "n": 0, "votes": {}, "round": 1, "wrong": "", "at": time.time()}
        elif do == "place":
            return class_puzzle_place()
        elif do == "end":
            pixel_class.pop("class_puzzle", None)
        else:
            return {"error": "bad"}
        return {"ok": True, "class_puzzle": class_puzzle_view()}
    if action == "line_show":          # 🧪 try one line of Python big on the projector, to explain an idea live
        if data.get("do") == "clear":
            pixel_class.pop("line_show", None)
            return {"ok": True, "line_show": None}
        line = str(data.get("line") or "").strip()
        if not line or "\n" in line or len(line) > pixel.TRY_LINE_MAX:
            return {"error": f"Type one line (up to {pixel.TRY_LINE_MAX} letters)."}
        pixel_class["line_show"] = dict(try_line(line), line=line, until=time.time() + pixel.LINE_SHOW_FOR)
        pixel_class["line_show"].pop("ok", None)
        return {"ok": True, "line_show": line_show_view()}
    if action == "short_wall":         # ⛳ the shortest working answers to one mission, on the projector
        do = data.get("do")
        if do == "start":
            if data.get("mission") not in pixel.LEVEL_BY_KEY:
                return {"error": "Pick a mission."}
            answers = short_wall_answers(data["mission"])
            if len(answers) < 2:
                return {"error": "Fewer than 2 different working answers to that one yet."}
            pixel_class["short_wall"] = {"key": data["mission"], "answers": answers, "reveal": False}
        elif do == "reveal" and pixel_class.get("short_wall"):
            pixel_class["short_wall"]["reveal"] = True
        elif do == "end":
            pixel_class.pop("short_wall", None)
        else:
            return {"error": "bad"}
        return {"ok": True, "short_wall": short_wall_view()}
    if action == "stuck_hint":         # 🧭 the first hint for everyone stuck on that mission now
        stuck = stuck_now()
        if not stuck or stuck["key"] != data.get("mission"):
            return {"error": "Nobody is stuck on that one now."}
        lv, now = pixel.LEVEL_BY_KEY[stuck["key"]], time.time()
        for q in players.values():
            on = pixel_online.get(q["id"]) or {}
            if q.get("pixel") and q["name"] in stuck["names"] and on.get("mission") == stuck["key"]:
                pixel_notes[q["id"]] = {"text": f"💡 A hint for {lv['name']}: {lv['hints'][0]}", "at": now}
        return {"ok": True, "sent": len(stuck["names"])}
    if action == "asks":               # 🙋 Ask a friend, on or off for the class
        pixel_class["asks_off"] = not data.get("on")
        if pixel_class["asks_off"]:
            pixel_class["asks"] = []
        pixel_save_soon()
        return {"ok": True}
    if action == "museum_theme":       # 🌟 the Museum's theme for the week ("" for none)
        text = data.get("text")
        text = " ".join(text.split())[:pixel.MUSEUM_THEME_MAX] if isinstance(text, str) else ""
        if text and not pixel.made_name_ok(text):
            return {"error": "Pick other words for the theme."}
        if text:
            pixel_class["museum_theme"] = text
            pixel_feed_add(f"🏛️ This week's Museum theme: {text}! Paint one and mark it 🌟 in the Museum.")
        else:
            pixel_class.pop("museum_theme", None)
        museum_changed()
        pixel_save_soon()
        return {"ok": True, "theme": text}
    if action == "team_goal":          # 🏆 a class goal about learning: what to count and how many. "" clears it
        what, need = data.get("what"), data.get("need")
        if what in (None, ""):
            pixel_class.pop("team_goal", None)
            return {"ok": True, "team_goal": None}
        if what not in pixel.TEAM_GOALS or type(need) is not int or not 1 <= need <= pixel.TEAM_GOAL_MAX:
            return {"error": "Pick what to count and a number."}
        pixel_class["team_goal"] = {"what": what, "need": need, "have": 0, "done": None,
                                    "start": {q["id"]: team_count(pixel_entry(q), what) for q in team_kids()}}
        _team_seen[0] = 0.0
        icon, words = pixel.TEAM_GOALS[what]
        pixel_feed_add(f"🏆 Class goal: {need} {words} together! {icon} Help each other get there.")
        pixel_save_soon()
        return {"ok": True, "team_goal": team_goal_view()}
    if action == "goal":               # 🎯 a class goal on the projector: everyone past one mission. "" clears it
        key = data.get("level")
        if key in (None, ""):
            pixel_class.pop("goal", None)
            return {"ok": True, "goal": None}
        if key not in pixel.LEVEL_BY_KEY:
            return {"error": "Pick a mission."}
        pixel_class["goal"] = key
        lv = pixel.LEVEL_BY_KEY[key]
        pixel_feed_add(f"🎯 Class goal: everyone finishes {pixel.CHAPTERS[lv['chapter']]['icon']} {lv['name']}! Help a friend get there.")
        return {"ok": True, "goal": pixel_goal_view()}
    if action == "today":              # 📝 today, student by student, for the teacher after class
        kids = pixel_day().get("kids") or {}
        rows = []
        for pid, kid in kids.items():
            q = players.get(pid)
            if not q or not q.get("pixel"):
                continue
            entry = pixel_entry(q)
            rows.append({"name": q["name"], "missions": kid.get("missions", 0), "stars": kid.get("stars", 0),
                         "squashed": kid.get("squashed", 0), "turns": kid.get("turns", 0) + kid.get("fixes", 0),
                         "now": next((pixel.LEVEL_BY_KEY[k]["name"] for k in pixel.LEVEL_ORDER       # their first unfinished one,
                                      if not (entry["solved"].get(k) or [False])[0]), "All done! 🏁"),       # whatever the teacher opened
                         "coded": bool(any(entry["runs"].values())), **today_time(kid)})
        rows.sort(key=lambda r: r["name"].lower())
        total = sum(sum(r["mins"].values()) for r in rows)
        return {"ok": True, "day": pixel_day_name(), "students": rows,
                "coding": round(100 * sum(r["mins"]["stage"] for r in rows) / total) if total else None}
    if action == "look":               # 👀 one student's open mission and their code from its last Show time
        q = next((q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")), None)
        if not q:
            return {"error": "No student with that name."}
        return {"ok": True, "look": pixel_look(q)}
    if action == "strips":             # ✂️ one chapter's missions as lines to cut out, for a lesson away from screens
        keys = [c["key"] for c in pixel.CHAPTERS]
        at = keys.index(data["chapter"]) if data.get("chapter") in keys else 0
        missions = [{"name": lv["name"], "job": lv["job"], "lines": [l for l in lv["reference"].split("\n") if l.strip()]}
                    for lv in pixel.LEVELS if lv["chapter"] == at]
        missions = [m for m in missions if len(m["lines"]) >= 2]          # one line is nothing to put in order
        return {"ok": True, "chapter": keys[at], "missions": missions,
                "chapters": [{"key": c["key"], "icon": c["icon"], "name": c["name"]} for c in pixel.CHAPTERS]}
    if action == "yearbook":           # 🎓 everyone's page for the end of term yearbook and certificates
        return {"ok": True, "rows": sorted((yearbook_row(q) for q in players.values() if q.get("pixel") and not q.get("admin")),
                                           key=lambda r: r["name"].lower())}
    if action == "book":               # 📘 one student's code book, or the list of names to pick from
        q = next((q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")), None)
        if q:
            return {"ok": True, "book": pixel_book(q)}
        return {"ok": True, "names": sorted((q["name"] for q in players.values() if q.get("pixel")), key=str.lower)}
    if action == "note_all":           # 📣 a word for everyone on Pixel Pals now: "5 minutes left!" and so on
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            return {"error": "Write a few words first."}
        text = re.sub(r"\s+", " ", text).strip()[:140]
        now, sent = time.time(), 0
        for pid, on in pixel_online.items():
            if now - on["seen"] <= ONLINE_GONE and pid in players:
                pixel_notes[pid] = {"text": text, "at": now}
                sent += 1
        return {"ok": True, "sent": sent}
    if action == "note":               # 📣 a word from the teacher on one student's screen: the first hint, or "I'm coming"
        q = next((q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")), None)
        if not q:
            return {"error": "No student with that name."}
        if data.get("kind") == "hint":
            lv = pixel.LEVEL_BY_KEY[pixel_open_key(q)]
            text = f"💡 A hint for {lv['name']}: {lv['hints'][0]}"
        elif data.get("kind") == "coming":
            text = "🙋 Your teacher is coming over to help. Great trying!"
        elif data.get("kind") == "praise":
            text = "🌟 Your teacher saw your work. Well done! Keep going!"
        else:
            return {"error": "Pick a note."}
        pixel_notes[q["id"]] = {"text": text, "at": time.time()}
        on = pixel_online.get(q["id"])
        return {"ok": True, "online": bool(on and time.time() - on["seen"] <= ONLINE_GONE)}
    if action == "nick_clear":         # 🏷️ the teacher takes a display name away: back to the login name
        kids = [q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not kids:
            return {"error": "No student with that name."}
        for q in kids:
            pixel_entry(q)["nick"] = ""
            spot = pixel_room["here"].get(q["id"])
            if spot:
                spot["name"] = hang_name(q)
                room_event("name", seat=spot["seat"], name=spot["name"], hid=spot["hid"], title="" if spot["hid"] else spot.get("title", ""))
        return {"ok": True}
    if action == "let_in":             # the teacher opens the Hang out for one student early
        kids = [q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not kids:
            return {"error": "No student with that name."}
        for q in kids:
            pixel_entry(q)["hang_let_in"] = bool(data.get("on"))
        return {"ok": True}
    if action == "lesson_time":        # 📚 everyone does some missions before Draw and the Hang out open. need 0 is off
        need = data.get("need")
        if type(need) is not int or not 0 <= need <= LESSON_MAX:
            return {"error": "Pick how many missions."}
        mins = data.get("mins", 0)
        if type(mins) is not int or not 0 <= mins <= LESSON_MINS_MAX:
            return {"error": "Pick how many minutes."}
        if need:
            lesson_start(need, mins)
        else:
            pixel_class.pop("lesson", None)
            room_event("lesson", loc=None)
        return {"ok": True}
    if action == "power":              # 🔋 how long a full battery lasts, or off
        speed = data.get("speed")
        if speed != "off" and speed not in pixel_power.SPEEDS:
            return {"error": "Pick how long power lasts."}
        pixel_class["power"] = speed
        for pid in list(pixel_room["here"]):
            if pid in players:
                power_touch(players[pid])
        return {"ok": True}
    if action == "bugmade_del":        # 🛠️ take away a bug a student made (it flies off every screen at the next look)
        pixel_class["made_bugs"] = [m for m in pixel_class.get("made_bugs", []) if m["id"] != data.get("bug")]
        pixel_save_soon()
        return {"ok": True}
    if action == "arcade_ideas":       # 💭 the idea helper (DeepSeek), on or off for the class
        pixel_class["arcade_ideas_on"] = bool(data.get("on"))
        pixel_save_soon()
        arcade_changed()
        return {"ok": True}
    if action == "arcade_ideas_list":  # 💭 every idea students typed, and what came back
        rows = [dict(i, name=hang_name(q)) for q in players.values() if q.get("pixel")
                for i in (q["pixel"].get("arcade") or {}).get("ideas", [])]
        return {"ok": True, "on": bool(pixel_class.get("arcade_ideas_on")), "ready": arcade_ai.ready(),
                "ideas": sorted(rows, key=lambda r: -r["at"])[:60]}
    if action == "arcade_play":        # 🕹️ everyone with the Hang out plays posted games, or only the makers have the Arcade
        pixel_class["arcade_play_off"] = not data.get("on")
        pixel_save_soon()
        arcade_changed()
        return {"ok": True}
    if action == "freeze":             # ❄️ every student's screen covered: 👀 Eyes on the teacher. Their work stays as it is
        pixel_freeze["on"] = bool(data.get("on"))
        return {"ok": True, "on": pixel_freeze["on"]}
    if action == "blocks":             # 🕐 the hour as 6 blocks of 10 minutes on every student's screen
        pixel_class["blocks_on"] = bool(data.get("on"))
        pixel_save_soon()
        return {"ok": True}
    if action == "checkin":            # 💛 the daily check-in, on or off
        pixel_class["checkin_off"] = not data.get("on")
        pixel_save_soon()
        return {"ok": True}
    if action == "checks":             # 🔮 Pip's check before some missions, on or off
        pixel_class["checks_off"] = not data.get("on")
        pixel_save_soon()
        return {"ok": True}
    if action == "bolt":               # 🤖 Bolt and new handshakes, on or off
        pixel_class["bolt_off"] = not data.get("on")
        room_event("cave", loc=None)
        for pid, spot in pixel_room["here"].items():
            if pid in players:
                spot["bolt"] = bolt_row(pixel_entry(players[pid]))
                room_event("bolt", seat=spot["seat"], bolt=spot["bolt"])
        return {"ok": True}
    if action == "tabs":               # 🔓 the Hang out opens step by step, or all at once for everyone
        pixel_class["tabs_open"] = not data.get("on")
        room_event("tabs", loc=None, open=pixel_class["tabs_open"])
        return {"ok": True}
    if action == "postcards":          # 💌 code postcards, on or off
        pixel_class["postcards_off"] = not data.get("on")
        pixel_save_soon()
        return {"ok": True}
    if action == "postcard_list":      # 💌 what students sent each other
        return {"ok": True, "cards": postcard_teacher_list()}
    if action == "postcard_del":       # 💌 the teacher takes one away
        q = players.get(data.get("id"))
        box = q["pixel"].get("postcards") if q and q.get("pixel") else None
        card = next((c for c in box or [] if c["id"] == data.get("card")), None)
        if not card:
            return {"error": "That postcard isn't there any more."}
        box.remove(card)
        pixel_save_soon()
        return {"ok": True}
    if action == "extras":             # ✨ the little-used extras, shown to everyone or only to students who used them
        pixel_class["extras_on"] = bool(data.get("on"))
        pixel_save_soon()
        return {"ok": True}
    if action == "shells":             # 🐚 a shell on your island for each new mission, on or off
        pixel_class["shells_off"] = not data.get("on")
        return {"ok": True}
    if action == "magic":              # 🪄 Magic in the Hang out, on or off
        pixel_class["magic_off"] = not data.get("on")
        room_event("magicoff", loc=None, on=bool(data.get("on")))
        for spot in pixel_room["here"].values():
            if pixel_class["magic_off"] and (spot["rest"] or "").startswith("ride:"):      # 🎢 off the Fun Park rides too
                spot["rest"] = None
                room_event("rest", seat=spot["seat"], name=None, x=spot["x"], y=spot["y"])
        return {"ok": True}
    if action == "power_fill":         # 🔋 a full battery for one student, on a hard day
        kids = [q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not kids:
            return {"error": "No student with that name."}
        for q in kids:
            power_mine(pixel_entry(q)).update(left=1.0, empty_at=0)
            power_touch(q)
        return {"ok": True}
    if action == "lesson_each":        # 📚 one student's own number of missions in Lesson time (None: the class's number)
        need = data.get("need")
        kids = [q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not kids:
            return {"error": "No student with that name."}
        if need is not None and (type(need) is not int or not 0 <= need <= LESSON_MAX):
            return {"error": "Pick how many missions."}
        for q in kids:
            entry = pixel_entry(q)
            if need is None:
                entry.pop("lesson_need", None)
            else:
                entry["lesson_need"] = need
            if pixel_class.get("lesson") and lesson_of(q) and q["id"] in pixel_room["here"]:
                room_leave(q["id"])                # more to do now: out of the Hang out until it's done
        pixel_save_soon()
        room_event("lesson", loc=None)
        return {"ok": True}
    if action in ("class_mission_ok", "class_mission_del"):      # ✍️ approve a student's class mission, or take it off
        m = next((m for m in kid_missions() if m["mid"] == data.get("mid")), None)
        if not m:
            return {"error": "That mission isn't there any more."}
        if action == "class_mission_ok":
            m["ok"] = True
            maker = players.get(m["pid"])
            if maker:
                pixel_feed_add(f"✍️ {maker['name']} made a class mission: {m['goal']}")
        else:
            kid_missions().remove(m)
        pixel_save_soon()
        return {"ok": True}
    if action == "easy_read":          # 🔈 one student's easy reading: bigger words, and each step read out by itself
        kids = [q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not kids:
            return {"error": "No student with that name."}
        for q in kids:
            entry = pixel_entry(q)
            if data.get("on"):
                entry["easy_read"] = True
            else:
                entry.pop("easy_read", None)
        pixel_save_soon()
        return {"ok": True}
    if action == "speed":              # 🧭 one student's speed: "gentle", "fast", or "" for the usual
        speed = data.get("speed")
        kids = [q for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not kids:
            return {"error": "No student with that name."}
        if speed not in ("", *pixel.PACES):
            return {"error": "Pick a speed."}
        for q in kids:
            entry = pixel_entry(q)
            if speed:
                entry["speed"] = speed
            else:
                entry.pop("speed", None)
        pixel_save_soon()
        return {"ok": True}
    if action == "lesson_let_go":      # 📚 the teacher says this student has done enough
        lesson = pixel_class.get("lesson")
        kids = [q["id"] for q in players.values() if q.get("pixel") and q["name"] == data.get("name")]
        if not lesson or not kids:
            return {"error": "No student with that name."}
        lesson["let_go"] += kids
        return {"ok": True}
    if action == "memory":             # 🪜 easing in to typing on or off for the whole class
        if data.get("on"):
            pixel_class.pop("memory_off", None)
        else:
            pixel_class["memory_off"] = True
        return {"ok": True}
    if action == "grasp":              # 💡 👀 Try it first and 🤔 Which line? on or off for the whole class
        if data.get("on"):
            pixel_class.pop("grasp_off", None)
        else:
            pixel_class["grasp_off"] = True
        return {"ok": True}
    if action == "room_words":
        pixel_room["words"] = bool(data.get("on"))
        room_event("words", on=pixel_room["words"])
        return {"ok": True}
    if action == "party":
        room_event("party", reward=None, meter=hang_view())
        return {"ok": True}
    if action == "swarm":              # 🐞 a bug swarm in the Hang out for the class to catch together (again: it flies off)
        if swarm_now() and not data.get("on", True):
            pixel_room["swarm"] = None
            room_event("swarm", loc=0, swarm=None, gone=True)
            return {"ok": True, "on": False}
        sw = swarm_now() or swarm_start()
        return {"ok": True, "on": True, "of": len(sw["bugs"])}
    if action == "timer":              # ⏱️ a countdown on every screen, then what comes next (or stop it)
        mins, then = data.get("mins"), data.get("then")
        if data.get("stop"):
            pixel_timer.update(until=0)
            return {"ok": True, "timer": None}
        if not isinstance(mins, (int, float)) or isinstance(mins, bool) or not 1 <= mins <= 60 or then not in TIMER_THEN:
            return {"error": "bad"}
        pixel_timer.update(until=time.time() + mins * 60, of=int(mins * 60), then=then, n=pixel_timer["n"] + 1)
        return {"ok": True, "timer": timer_view()}
    if action == "breather":           # 🫧 every screen takes a calm breather together, with their own pal
        pixel_breather["at"] = time.time()
        return {"ok": True}
    if action == "rush":               # ⚡ Double coins for every mission, for a few minutes
        on = bool(data.get("on"))
        pixel_rush["until"] = time.time() + pixel.RUSH_SECONDS if on else 0
        if on:
            pixel_feed_add(f"⚡ Double coins for every mission, for {pixel.RUSH_SECONDS // 60} minutes!")
        room_event("rush", left=pixel_rush_left())
        return {"ok": True, "left": pixel_rush_left()}
    if action == "eggs":               # 🥚 the teacher gives everyone an egg (the next class party egg)
        meter = hang_meter()
        meter["eggs"] = meter.get("eggs", 0) + 1
        reward = party_egg_reward(meter["eggs"])
        pixel_feed_add(f"🥚 {reward['name'][2:]}, from your teacher!")
        room_event("party", reward=reward, meter=hang_view())
        pixel_save_soon()
        return {"ok": True, "egg": reward["key"]}
    if action == "shower":
        if pixel_room["open"] and not pixel_room["shower"]:
            if pixel_room.get("birthday"):
                pixel_room["shower_after_birthday"] = True
                return {"ok": True, "waiting": True,
                        "message": "The star shower starts right after the song."}
            room_start_shower()
        return {"ok": True}
    if action == "code_race":          # everyone outside in the Hang out is in, and anyone can leave
        if not pixel_room["open"]:
            return {"error": "Open the Hang out first."}
        if pixel_room.get("wedding"):
            return {"error": "A wedding is on right now. Wait for it to finish."}
        if pixel_room.get("birthday"):
            return {"error": "A birthday party is on right now. Start the race after the song."}
        if pixel_room["game"] and pixel_room["game"]["phase"] != "results":
            return {"error": "A game is on right now. Press ⏹ End this game first."}
        seats = [s["seat"] for s in pixel_room["here"].values() if not s["loc"]]
        if len(seats) < 2:
            return {"error": "At least 2 students need to be in the Hang out, outside their homes."}
        pixel_room["game_serial"] += 1
        pixel_room["game"] = {"id": pixel_room["game_serial"], "kind": "code", "phase": "lobby", "host": seats[0],
                              "joined": seats, "until": time.time() + GAME_JOIN_SECONDS, "rewards": {}}
        room_event("game", message=f"💻 Code race for everyone! It starts in {GAME_JOIN_SECONDS} seconds.", moment="game", focus=seats[0])
        return {"ok": True, "count": len(seats)}
    if action == "birthday":           # 🎂 the teacher starts one student's birthday party
        return birthday_teacher(data)
    if action == "photo":              # 📸 everyone outside lines up in the Park, in rows, for a picture
        if not pixel_room["open"]:
            return {"error": "Open the Hang out first."}
        if pixel_room.get("wedding"):
            return {"error": "A wedding is on right now. Take the photo after it finishes."}
        if pixel_room.get("birthday"):
            return {"error": "A birthday party is on right now. Take the photo after the song."}
        if pixel_room["game"] and pixel_room["game"]["phase"] != "results":
            return {"error": "A game is on right now. Press ⏹ End this game first."}
        inside = sum(1 for s in pixel_room["here"].values() if s["loc"])
        class_photo()
        if inside:
            friends = "friend was" if inside == 1 else "friends were"
            return {"ok": True, "inside": inside,
                    "message": f"📸 Done! {inside} {friends} inside a home, so they're not in this one."}
        return {"ok": True}
    if action == "big_show":           # 🎬 one student's Free stage show, full size on the projector
        return pixel_big_show(data)
    if action == "recap":              # 📋 the end-of-lesson recap, full size on the projector
        return pixel_recap_show()
    if action == "lesson":             # 🧩 a problem several students have, big on the projector, with no names
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            return {"error": "Pick a problem first."}
        count = data.get("count") if isinstance(data.get("count"), int) and not isinstance(data.get("count"), bool) else 0
        pixel_lesson["n"] += 1
        line = data.get("line") if isinstance(data.get("line"), str) and pixel.made_name_ok(data.get("line")) else ""
        pixel_lesson["lesson"] = {"lesson_id": pixel_lesson["n"], "text": text.strip()[:300], "count": max(0, min(count, 99)), "line": line.strip()[:80]}
        return {"ok": True}
    if action in ("card_board", "card_reveal"):      # 🗂️ Whose card? one student's card big on the projector, then whose it is
        q = players.get(data.get("id")) if isinstance(data.get("id"), str) else None
        facts = q and (q.get("pixel") or {}).get("card")
        if not facts:
            return {"error": "That card isn't there any more."}
        pixel_lesson["n"] += 1
        pixel_lesson["lesson"] = {"lesson_id": pixel_lesson["n"], "kind": "card", "card": facts,
                                  "name": q["name"] if action == "card_reveal" else ""}
        return {"ok": True}
    if action == "end_game":           # no prizes: nobody finished the round
        game_finish("The teacher ended this game.")
        return {"ok": True}
    if action == "open":
        key = data.get("level")
        pixel_class["open"] = pixel.LEVEL_ORDER.index(key) if key in pixel.LEVEL_ORDER else 0
        return {"ok": True}
    return {"error": "Unknown action."}


# ---- 🕹️ The Arcade: whole games in real Python, posted for the class to play ----------------
# A game's code never runs here: each player's browser runs it in pixel_arcade_frame.html,
# sealed off from the page. The server keeps the games, who played them and the high scores.
# A game lives in its maker's entry: entry["arcade"]["games"] = [{gid, title, code, at, pub?}],
# and "pub" is the copy the class plays: {title, code, pics, low, at, plays, players, scores}.
# Both counters start from the clock, not 0: after a restart the projector's page (or an Arcade page
# open across it) still has the old number, and a new show or change must be a bigger number than it.
pixel_arcade_show = {"n": int(time.time() * 1000), "game": None}     # 🎬 the game the teacher put on the projector, in memory only
pixel_arcade_seq = {"n": int(time.time() * 1000)}       # goes up whenever the class's games, plays, scores or likes change, in memory only


def arcade_changed():
    pixel_arcade_seq["n"] += 1
ARCADE_FEED_GAP = 600                         # seconds between "posted a game" lines for one student


def arcade_of(entry):
    a = entry.setdefault("arcade", {})
    for key, value in (("games", []), ("won", False), ("let_in", False), ("pay_day", ["", 0]), ("fed", 0), ("saves", {})):
        a.setdefault(key, value)
    if not a["won"] and any((entry["solved"].get(key) or [False])[0] for key in (pixel.LEVEL_ORDER[-1],) + pixel.ARCADE_WON_AT):
        a["won"] = True             # kept, so a chapter added later never locks it again
    return a


def arcade_open(entry):
    a = arcade_of(entry)
    return bool(entry.get("admin") or a["let_in"] or a["won"])


def arcade_needs(entry):
    """Missions left before the Arcade opens by itself."""
    if arcade_open(entry):
        return 0
    return sum(1 for key in pixel.LEVEL_ORDER if not (entry["solved"].get(key) or [False])[0])


def arcade_find(gid):
    """(maker, game) for a game id, or (None, None)."""
    if not pixel_arcade.gid_ok(gid):
        return None, None
    for q in players.values():
        if q.get("pixel"):
            for g in (q["pixel"].get("arcade") or {}).get("games", []):
                if g["gid"] == gid:
                    return q, g
    return None, None


def arcade_row(q, g, pid=None):
    pub = g["pub"]
    return {"gid": g["gid"], "title": pub["title"], "by": hang_name(q), "mine": q["id"] == pid,
            "plays": pub["plays"], "players": len(pub["players"]), "low": pub["low"], "at": pub["at"],
            "snap": pub.get("snap"), "likes": len(pub.get("likes", [])), "liked": pid in pub.get("likes", []),
            "top": [{"name": arcade_name(r), "score": r["score"]} for r in pub["scores"][:3]]}


def arcade_name(row):
    """The name on a score row as it should show now: hidden if they've since hidden their name."""
    q = players.get(row["pid"])
    return hang_name(q) if q else row["name"]


def arcade_list(pid=None):
    rows = [arcade_row(q, g, pid) for q in players.values() if q.get("pixel")
            for g in (q["pixel"].get("arcade") or {}).get("games", []) if g.get("pub")]
    rows.sort(key=lambda r: -r["at"])
    return rows


def arcade_pictures(p, entry, code=None):
    names = pixel_arcade.picture_names(entry["drawings"], pixel_pal(entry)["key"])
    return pixel_arcade.pictures_for(names, pixel.PIP, code)


def arcade_mine(g):
    pub = g.get("pub")
    return {"gid": g["gid"], "title": g["title"], "code": g["code"], "at": g["at"], "starter": g.get("starter"), "plan": g.get("plan"),
            "posted": bool(pub), "changed": bool(pub and (pub["code"] != g["code"] or pub["title"] != g["title"])),
            "plays": pub["plays"] if pub else 0, "players": len(pub["players"]) if pub else 0,
            "bugs": list(pub.get("bugs", [])) if pub else []}


def arcade_can_play(entry):
    """Playing the class's games: anyone who can make them, or who has the Hang out once a game is posted."""
    return arcade_open(entry) or (not pixel_class.get("arcade_play_off") and not pixel_hang_needs(entry) and any(
        g.get("pub") for q in players.values() if q.get("pixel") for g in (q["pixel"].get("arcade") or {}).get("games", [])))


def arcade_view(p, since=None):
    """since: the n of the page's last look. Nothing changed since then: just {"same": True}, so a
    page asking every 20 s doesn't fetch every card picture again."""
    if since == pixel_arcade_seq["n"]:
        return {"same": True, "n": since}
    entry = pixel_entry(p)
    a = arcade_of(entry)
    if not arcade_open(entry):
        return {"n": pixel_arcade_seq["n"], "open": False, "play": arcade_can_play(entry), "needs": arcade_needs(entry),
                "class": arcade_list(p["id"]) if arcade_can_play(entry) else [], "mine": []}
    return {"n": pixel_arcade_seq["n"], "open": True, "play": True, "mine": [arcade_mine(g) for g in a["games"]], "class": arcade_list(p["id"]),
            "saves": {g["gid"]: a["saves"][g["gid"]] for g in a["games"] if g["gid"] in a["saves"]},
            "pics": arcade_pictures(p, entry), "starters": pixel_arcade.STARTERS,
            "steps": pixel_arcade.STEPS, "steps_mark": pixel_arcade.STEPS_MARK, "missions": pixel_arcade.MISSIONS_VIEW,
            "max_games": pixel_arcade.MAX_GAMES, "max_code": pixel_arcade.MAX_CODE, "title_max": pixel_arcade.TITLE_MAX,
            "maker_pay": pixel_arcade.MAKER_PAY, "ideas": arcade_ideas_state(a), "kit_tabs": arcade_ai.KIT_TABS}


# ---- 💭 The idea helper ------------------------------------------------------------------
IDEAS_A_DAY, HINTS_A_DAY, IDEAS_KEPT = 5, 20, 10


def arcade_ideas_unlocked(a):
    """A kid plans their own game after posting one (the 📘 First game teaches the kit first)."""
    return any(g.get("pub") for g in a["games"])


def arcade_ai_day(a):
    day = a.get("ai_day")
    if not day or day.get("day") != pixel_day_name():
        day = a["ai_day"] = {"day": pixel_day_name(), "ideas": 0, "hints": 0}
    return day


def arcade_ideas_state(a):
    day = arcade_ai_day(a)
    return {"on": bool(pixel_class.get("arcade_ideas_on")) and arcade_ai.ready(), "unlocked": arcade_ideas_unlocked(a),
            "left": max(0, IDEAS_A_DAY - day["ideas"]), "hints_left": max(0, HINTS_A_DAY - day["hints"])}


def arcade_ai_text_bad(text):
    return bool(arcade_words_bad(text.replace('"', " ")))


def arcade_ai_post(data):
    """💭 action "idea" (text): a plan, and a new game that starts from 🆕 with the plan in its yellow box.
    action "stuck" (gid, error): one hint for the step the kid is on. Checks and counting happen under the lock,
    the call to DeepSeek outside it (it can take 10 s), and the result is kept under the lock again."""
    action = data.get("action")
    with lock:
        p = players.get(data.get("id")) if isinstance(data.get("id"), str) else None
        if not p:
            return {"error": "join"}
        entry = pixel_entry(p)
        a = arcade_of(entry)
        if not arcade_open(entry):
            return {"error": "🔒 The Arcade opens when every mission is done."}
        if not pixel_class.get("arcade_ideas_on") or not arcade_ai.ready():
            return {"error": "💭 The idea helper is off right now. Ask your teacher."}
        if not arcade_ideas_unlocked(a):
            return {"error": "💭 Post a game first (📘 First game is a good one), then plan your own."}
        day = arcade_ai_day(a)
        if action == "idea":
            idea = " ".join(str(data.get("text") or "").split())
            if len(idea) < 4:
                return {"error": "Tell me a bit more about your game idea."}
            if len(idea) > arcade_ai.IDEA_MAX:
                return {"error": f"Keep it under {arcade_ai.IDEA_MAX} letters: the main idea is enough."}
            if arcade_ai_text_bad(idea):
                return {"error": "Some words in that aren't OK for the class. Try saying it another way."}
            if arcade_ai.personal(idea):
                return {"error": arcade_ai.PRIVATE}
            if arcade_ai.theme_bad(idea):       # 🛡️ never sent: a kind redirect, and the teacher sees it was typed
                ideas = a.setdefault("ideas", [])
                ideas.insert(0, {"idea": idea, "at": int(time.time()), "ok": False, "title": "", "say": arcade_ai.REDIRECT,
                                 "steps": [], "stopped": True})
                del ideas[IDEAS_KEPT:]
                pixel_save_soon()
                return {"ok": True, "kinder": arcade_ai.REDIRECT}
            if len(a["games"]) >= pixel_arcade.MAX_GAMES:
                return {"error": f"You have {pixel_arcade.MAX_GAMES} games. Delete one to start another."}
            if day["ideas"] >= IDEAS_A_DAY:
                return {"error": f"That's {IDEAS_A_DAY} ideas today! Build one of them, and plan more tomorrow."}
            day["ideas"] += 1
        elif action == "stuck":
            g = next((g for g in a["games"] if g["gid"] == data.get("gid")), None)
            if not g or not g.get("plan"):
                return {"error": "That game isn't there any more."}
            if day["hints"] >= HINTS_A_DAY:
                return {"error": "That's all the hints for today. Try the 📖 Game kit, or ask a friend or your teacher."}
            plan = g["plan"]
            step = plan["steps"][min(plan.get("at", 0), len(plan["steps"]) - 1)]
            idea, code = plan["idea"], g["code"][:pixel_arcade.MAX_CODE]
            error = str(data.get("error") or "")[:240]
            day["hints"] += 1
        else:
            return {"error": "bad"}
    try:
        if action == "idea":
            got = arcade_ai.plan(idea, arcade_ai_text_bad)
        else:
            got = arcade_ai.stuck(idea, step, code, error, arcade_ai_text_bad)
    except arcade_ai.Unavailable:
        with lock:
            day = arcade_ai_day(a)
            day["ideas" if action == "idea" else "hints"] = max(0, day["ideas" if action == "idea" else "hints"] - 1)
        return {"error": "💭 The idea helper didn't answer. Try again in a minute, or use the 📖 Game kit."}
    with lock:
        if action == "stuck":
            g["plan"]["hints"] = g["plan"].get("hints", 0) + 1
            pixel_save_soon()
            return dict(got, ok=True)
        ideas = a.setdefault("ideas", [])
        ideas.insert(0, {"idea": idea, "at": int(time.time()), "ok": got["ok"], "title": got["title"], "say": got["say"],
                         "steps": [s["title"] for s in got["steps"]]})
        del ideas[IDEAS_KEPT:]
        if not got["ok"]:
            pixel_save_soon()
            return {"ok": True, "kinder": got["say"]}
        if len(a["games"]) >= pixel_arcade.MAX_GAMES:
            return {"error": f"You have {pixel_arcade.MAX_GAMES} games. Delete one to start another."}
        gid = pixel_arcade.new_gid({g["gid"] for q in players.values() if q.get("pixel")
                                    for g in (q["pixel"].get("arcade") or {}).get("games", [])})
        a["games"].insert(0, {"gid": gid, "title": pixel_arcade.clean_title(got["title"]),
                              "code": pixel_arcade.clean_code(arcade_ai.START), "at": int(time.time()),
                              "plan": {"idea": idea, "say": got["say"], "steps": got["steps"], "at": 0}})
        pixel_save_soon()
        return {"ok": True, "gid": gid, "mine": [arcade_mine(g) for g in a["games"]], "ideas": arcade_ideas_state(a)}


def arcade_game(p, gid):
    """A posted game, ready to play: its code, its maker's pictures, and its high scores."""
    q, g = arcade_find(gid)
    if not g or not g.get("pub"):
        return {"error": "That game isn't in the Arcade any more."}
    if p is not None and not arcade_can_play(pixel_entry(p)):
        return {"error": "🔒 The Arcade opens with the Hang out."}
    pub = g["pub"]
    return {"gid": gid, "title": pub["title"], "by": hang_name(q), "mine": q is p, "code": pub["code"], "pics": pub["pics"],
            "likes": len(pub.get("likes", [])), "liked": bool(p) and p["id"] in pub.get("likes", []),
            "saved": arcade_of(pixel_entry(p))["saves"].get(gid) if p else None,
            "low": pub["low"], "plays": pub["plays"], "scores": [{"name": arcade_name(r), "score": r["score"], "me": r["pid"] == (p or {}).get("id")} for r in pub["scores"]]}


def arcade_words_bad(code):
    """The line of the first words the class shouldn't see, or None. Classmates can read the whole game
    (👀 Code), so strings, # notes and names all count. Strings and notes are checked as text; a name
    is checked a piece at a time, so is_hit or has_hit (where "shit" hides across two words) are fine."""
    import io
    import tokenize
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        tokens = None
    if tokens is None:                       # code that doesn't tokenize: check its strings and notes line by line
        for n, text in enumerate(code.split("\n"), 1):
            if any(not pixel.made_name_ok(m) for m in SHOW_STRING.findall(text)):
                return n
        return None
    texts = {tokenize.STRING, tokenize.COMMENT} | {getattr(tokenize, k) for k in ("FSTRING_MIDDLE", "TSTRING_MIDDLE") if hasattr(tokenize, k)}
    for tok in tokens:
        if tok.type in texts:
            for k, line in enumerate(tok.string.split("\n")):
                if not pixel.made_name_ok(line):
                    return tok.start[0] + k
        elif tok.type == tokenize.NAME:
            if any(part and not pixel.made_name_ok(part) for part in re.split(r"[^A-Za-z]+", tok.string)):
                return tok.start[0]
    return None


def arcade_do(p, data):
    entry = pixel_entry(p)
    a = arcade_of(entry)
    action = data.get("action")
    if action == "keep":                     # 💾 a game's save() for this player: their own games, or any they can play
        q, g = arcade_find(data.get("gid"))
        text = data.get("data")
        if not g or not (q is p or (g.get("pub") and arcade_can_play(entry))):
            return {"error": "That game isn't in the Arcade any more."}
        if not isinstance(text, str) or len(text) > pixel_arcade.SAVE_MAX:
            return {"error": "bad"}
        saves = a["saves"]
        saves.pop(g["gid"], None)
        if text != "null":
            saves[g["gid"]] = text
            while len(saves) > pixel_arcade.SAVES_KEPT:          # the oldest goes first
                saves.pop(next(iter(saves)))
        pixel_save_soon()
        return {"ok": True}
    if action == "crash":                    # 🐛 a player's run hit a mistake: the maker sees it next time they open the game
        q, g = arcade_find(data.get("gid"))
        if not g or not g.get("pub") or not arcade_can_play(entry):
            return {"error": "That game isn't in the Arcade any more."}
        text, line, tip = data.get("text"), data.get("line"), data.get("tip", "")
        if not isinstance(text, str) or not text.strip() or not (line is None or type(line) is int) or not isinstance(tip, str):
            return {"error": "bad"}
        bugs = g["pub"].setdefault("bugs", [])
        text = text.strip()[:200]
        same = next((b for b in bugs if b["text"] == text and b["line"] == line), None)
        if same:
            same["count"] += 1
        elif len(bugs) < pixel_arcade.BUGS_KEPT:
            bugs.append({"text": text, "line": line, "count": 1, **({"tip": tip.strip()[:240]} if tip.strip() else {})})     # 💡 the plain words the player saw
        pixel_save_soon()
        return {"ok": True}
    if action in ("play", "score", "like"):  # playing someone's game is open to anyone who can see it
        q, g = arcade_find(data.get("gid"))
        if not g or not g.get("pub"):
            return {"error": "That game isn't in the Arcade any more."}
        if not arcade_can_play(entry):
            return {"error": "🔒 The Arcade opens with the Hang out."}
        if action == "like":                 # ❤️ one each, and a second tap takes it back. Not for your own
            likes = g["pub"].setdefault("likes", [])
            if q is p:
                return {"error": "That's your own game!"}
            if p["id"] in likes:
                likes.remove(p["id"])
            else:
                likes.append(p["id"])
            pixel_save_soon()
            return {"ok": True, "likes": len(likes), "liked": p["id"] in likes}
        return arcade_played(p, q, g, data) if action == "play" else arcade_scored(p, g, data)
    if not arcade_open(entry):
        return {"error": f"🔒 The Arcade opens when every mission is done."}
    games = a["games"]
    if action == "new":
        if len(games) >= pixel_arcade.MAX_GAMES:
            return {"error": f"You have {pixel_arcade.MAX_GAMES} games. Delete one to start another."}
        start = pixel_arcade.STARTER_BY_KEY.get(data.get("starter"))
        title, code = "", ""
        if start:
            title, code = start["name"].split(" ", 1)[1], start["code"]
        elif data.get("remix"):             # 🔁 a copy of a posted game, to read and change
            q, g = arcade_find(data.get("remix"))
            if not g or not g.get("pub"):
                return {"error": "That game isn't in the Arcade any more."}
            title, code = pixel_arcade.clean_title(f"{g['pub']['title']} remix"), g["pub"]["code"]
            if q is not p:
                code = f"# 🔁 A remix of {g['pub']['title']} by {hang_name(q)}\n" + code
        else:
            code = pixel_arcade.BLANK
        gid = pixel_arcade.new_gid({g["gid"] for q in players.values() if q.get("pixel")
                                    for g in (q["pixel"].get("arcade") or {}).get("games", [])})
        games.insert(0, {"gid": gid, "title": title, "code": pixel_arcade.clean_code(code), "at": int(time.time()),
                         **({"starter": start["key"]} if start and start["key"] in pixel_arcade.MISSIONS else {})})
        pixel_save_soon()
        return {"ok": True, "gid": gid, "mine": [arcade_mine(g) for g in games]}
    g = next((g for g in games if g["gid"] == data.get("gid")), None)
    if not g:
        return {"error": "That game isn't there any more."}
    if action == "plan_step":          # 💭 ✓ I did this step / ↩ back a step / ✕ put the plan away (or back)
        plan, at = g.get("plan"), data.get("at")
        if not plan:
            return {"error": "bad"}
        if type(at) is int and 0 <= at <= len(plan["steps"]):
            plan["at"] = at
        if isinstance(data.get("hidden"), bool):
            plan["hidden"] = data["hidden"]
        pixel_save_soon()
        return {"ok": True, "plan": plan}
    if action == "save":
        if "title" in data:
            g["title"] = pixel_arcade.clean_title(data.get("title"))
        if "code" in data:
            g["code"] = pixel_arcade.clean_code(data.get("code"))
        g["at"] = int(time.time())
        pixel_save_soon()
        return {"ok": True, "game": arcade_mine(g)}
    if action == "delete":
        games.remove(g)
        pixel_save_soon()
        return {"ok": True, "mine": [arcade_mine(g) for g in games]}
    if action == "revert":             # ↩ back to the version the class plays, after a change went wrong
        if not g.get("pub"):
            return {"error": "This game isn't posted, so there's no posted version to go back to."}
        g["code"], g["title"], g["at"] = g["pub"]["code"], g["pub"]["title"], int(time.time())
        pixel_save_soon()
        return {"ok": True, "game": arcade_mine(g)}
    if action == "unpost":
        g.pop("pub", None)
        pixel_save_soon()
        return {"ok": True, "game": arcade_mine(g)}
    if action == "post":
        if not g["title"]:
            return {"error": "Give your game a name first."}
        if not pixel.made_name_ok(g["title"]):
            return {"error": "Pick a different name: that one isn't OK for the class."}
        if not g["code"].strip():
            return {"error": "Your game has no code yet."}
        bad = arcade_words_bad(g["code"])
        if bad:
            return {"error": f"Some words on line {bad} aren't OK for the class. Change them, then post again.", "line": bad}
        same = pixel_arcade.unchanged_from(g["code"], [(f"{h['pub']['title']} by {hang_name(q)}", h["pub"]["code"])
                                                       for q in players.values() if q is not p and q.get("pixel")
                                                       for h in (q["pixel"].get("arcade") or {}).get("games", []) if h.get("pub")])
        if g.get("plan") and pixel_arcade._plain(g["code"]) == pixel_arcade._plain(arcade_ai.START):
            return {"error": "Your game is still empty. Do step 1 of your plan (the yellow box) first."}
        if g.get("starter") and not g.get("pub") and pixel_arcade.needs_mission(g["code"], g["starter"]):
            return {"error": "Finish one 🎯 mission first: the yellow box shows 3 ways to make this game yours."}
        if same and not g.get("pub"):
            return {"error": f"Change something first: it's still {same}. Try an idea from the 🎯 list at the top."}
        old = g.get("pub") or {"plays": 0, "players": [], "scores": [], "likes": []}
        first = not any(x.get("pub") for x in games)
        g["pub"] = {"title": g["title"], "code": g["code"], "pics": arcade_pictures(p, entry, g["code"]),
                    "low": pixel_arcade.low_wins(g["code"]), "at": int(time.time()),
                    "plays": old["plays"], "players": old["players"], "scores": old["scores"], "likes": old.get("likes", []),
                    "snap": pixel_arcade.clean_snap(data.get("snap")) or old.get("snap")}
        earned = []
        pixel_badge(p, "arcade", earned)
        if time.time() - a["fed"] > ARCADE_FEED_GAP:
            a["fed"] = int(time.time())
            pixel_feed_add(f"🕹️ {hang_name(p)} {'updated their game' if 'at' in old else 'posted a new game'}: {g['title']}!")
            room_event("arcade", by=hang_name(p), title=g["title"], new="at" not in old,       # a banner for everyone in the Hang out
                       play=not pixel_class.get("arcade_play_off"))
        pixel_save_soon()
        return {"ok": True, "game": arcade_mine(g), "badges": earned, "first": first}
    return {"error": "bad"}


def arcade_played(p, q, g, data):
    pub, now = g["pub"], time.time()
    last = pixel_arcade_plays.get((p["id"], g["gid"]), 0)
    if now - last < pixel_arcade.PLAY_GAP:       # starting again this soon isn't another play...
        return {"ok": True}                      # ...and doesn't move the clock, or a quick replay loop never counts
    pixel_arcade_plays[(p["id"], g["gid"])] = now
    pub["plays"] += 1
    paid = 0
    if q is not p and p["id"] not in pub["players"]:
        pub["players"].append(p["id"])
        a = arcade_of(pixel_entry(q))
        today = pixel_day_name()
        if a["pay_day"][0] != today:
            a["pay_day"] = [today, 0]
        paid = max(0, min(pixel_arcade.MAKER_PAY, pixel_arcade.MAKER_PAY_DAY - a["pay_day"][1]))
        if paid:
            a["pay_day"][1] += paid
            pixel_pay(q, paid, play=False)
    pixel_save_soon()
    return {"ok": True, "paid": paid}


def arcade_scored(p, g, data):
    score = data.get("score")
    if type(score) is not int or abs(score) > pixel_arcade.MAX_SCORE:
        return {"error": "bad"}
    pub = g["pub"]
    best = pixel_arcade.score_add(pub["scores"], p["id"], hang_name(p), score, pub["low"])
    pixel_save_soon()
    rank = next((i + 1 for i, r in enumerate(pub["scores"]) if r["pid"] == p["id"]), None)
    return {"ok": True, "best": best, "rank": rank,
            "scores": [{"name": arcade_name(r), "score": r["score"], "me": r["pid"] == p["id"]} for r in pub["scores"]]}


pixel_arcade_plays = {}       # (player, game) -> when they last pressed ▶ Play, in memory only



def pixel_get(path, query):
    if path == "/pixel/room":               # waits for news, so a tap reaches every screen at once
        try:
            after = int(query.get("after", ["-1"])[0])
        except ValueError:
            after = -1
        if after >= 0 and query.get("wait") and pixel_room["open"] and pixel_room["seq"] <= after:
            with room_news:       # checked again while held, so news that lands just before the wait isn't missed for 5 s
                room_news.wait_for(lambda: pixel_room["seq"] > after or not pixel_room["open"], .2 if pixel_room.get("game") else 5)
        with lock:
            try:
                watch = int(query.get("loc", ["0"])[0])
            except ValueError:
                watch = 0
            return room_view(players.get(query.get("id", [""])[0]), after, watch)
    with lock:
        if path == "/pixel/overview":       # the projector has no login, so no student rows
            over = pixel_overview()
            return {"feed": over["feed"], "room_open": pixel_room["open"], "address": f"http://{get_lan_ip()}:{PORT}/pixel",
                    "rush": pixel_rush_left(), "goal": over["goal"], "team_goal": over["team_goal"], "today_idea": today_idea_view(), "monster": monster_view(), "bug_day": bug_day_view(), "short_wall": short_wall_view(), "symbol_race": symbol_race_view(), "line_show": line_show_view(), "class_puzzle": class_puzzle_view()}
        if path == "/pixel/class":          # 💻 the projector's board: everyone here, and the newest shows
            try:
                after = int(query.get("after", ["0"])[0])
            except ValueError:
                after = 0
            return pixel_class_board(after, set(query.get("have", [""])[0].split(",")))
        if path == "/pixel/gallery":        # 🖼️ the class gallery: the projector (no id), or a student with their ⭐ stars
            p = players.get(query.get("id", [""])[0])
            return gallery_view(p if p and p.get("pixel") else None)
        if path == "/pixel/cpuzzle":        # 🧩 the class puzzle card, with this student's own pick
            p = players.get(query.get("id", [""])[0])
            return {"class_puzzle": class_puzzle_view(p if p and p.get("pixel") else None)}
        if path == "/pixel/bugday":         # 🐛 the Bug of the day card, with this student's own vote
            p = players.get(query.get("id", [""])[0])
            return {"bug_day": bug_day_view(p if p and p.get("pixel") else None)}
        if path == "/pixel/hush":           # ❄️ 🕐 small and quick, so a freeze lands within a few seconds
            return hush_view()
        if path == "/pixel/rush":           # ⚡ how long the teacher's Double coins has left, for every page to ask now and then
            p = players.get(query.get("id", [""])[0])
            if p and p.get("pixel"):        # and 🙋 who is online, for the teacher
                lines = query.get("l", [""])[0]
                pixel_online_touch(p, query.get("v", [""])[0], query.get("m", [""])[0],
                                   lines=min(int(lines), pixel.LINES_MAX) if lines.isascii() and lines.isdigit() else 0,
                                   hand=query.get("h", [""])[0] == "1")
                note = pixel_notes.pop(p["id"], None)
                out = {"left": pixel_rush_left(), "lesson": lesson_of(p)}
                if note and time.time() - note["at"] <= NOTE_KEEP:
                    out["note"] = note["text"]
                out.update(friend_ask_news(p))          # 🙋
                if breather_now():
                    out["breather"] = breather_now()
                if monster_now():
                    out["monster"] = monster_view(p)
                if timer_view():
                    out["timer"] = timer_view()
                return out
            return {"left": pixel_rush_left(), "timer": timer_view()}
        if path == "/pixel/bigshow":        # the projector asks for the next 🎬 Big screen show
            if query.get("now"):
                return {"n": pixel_bigshow["n"]}
            try:
                after = int(query.get("after", ["0"])[0])
            except ValueError:
                after = 0
            show = pixel_bigshow["show"]
            if not show or show["show_id"] <= after:
                return {"n": pixel_bigshow["n"]}
            return show
        if path == "/pixel/lesson":         # and for the next 🧩 Same problem
            try:
                after = int(query.get("after", ["0"])[0])
            except ValueError:
                after = 0
            lesson = pixel_lesson["lesson"]
            return lesson if lesson and lesson["lesson_id"] > after else {"n": pixel_lesson["n"]}
        if path == "/pixel/recap":          # and for the next 📋 Today's recap
            if query.get("now"):
                return {"n": pixel_recap["n"]}
            try:
                after = int(query.get("after", ["0"])[0])
            except ValueError:
                after = 0
            recap = pixel_recap["recap"]
            if not recap or recap["recap_id"] <= after:
                return {"n": pixel_recap["n"]}
            return recap
        if path == "/pixel/arcade/show":    # and for the next 🕹️ Arcade game on the big screen
            try:
                after = int(query.get("after", ["0"])[0])
            except ValueError:
                after = 0
            show = pixel_arcade_show["game"]
            if not show or show["show_id"] <= after:
                return {"n": pixel_arcade_show["n"]}
            out = arcade_game(None, show["gid"])
            return dict(out, show_id=show["show_id"]) if "code" in out else {"n": pixel_arcade_show["n"]}
        p = players.get(query.get("id", [""])[0])
        if not p:
            return {"you": None}
        if path == "/pixel/arcade":
            try:
                since = int(query.get("since", [""])[0])
            except ValueError:
                since = None
            return arcade_view(p, since)
        if path == "/pixel/arcade/game":
            return arcade_game(p, query.get("gid", [""])[0])
        if path == "/pixel/state":
            return pixel_state(p)
        if path == "/pixel/level":
            entry, key = pixel_entry(p), query.get("level", [""])[0]
            xm = xmas_open(query.get("xmas", [""])[0]) if key == "free" else None      # 🎄 open to everyone, whatever mission they are up to
            if xm:
                return pixel_xmas_level(entry, xm)
            return pixel_level(entry, key) if pixel_is_open(entry, key) else {"error": "🔒 Finish the mission before this one first."}
        return {"error": "not found"}


def pixel_post(path, data):
    if path == "/pixel/teacher":
        with lock:
            if str(data.get("key", "")) != ADMIN_KEY:
                return {"error": "Wrong admin key."}
            if data.get("action") == "overview":
                return dict(pixel_overview(), address=f"http://{get_lan_ip()}:{PORT}/pixel")
            out = pixel_teacher(data)
            save_state()
            return out
    if path == "/pixel/arcade/ai":         # 💭 the idea helper: DeepSeek is asked without holding the class's lock
        return arcade_ai_post(data)
    with lock:
        pid = data.get("id")
        p = players.get(pid) if isinstance(pid, str) else None
        if not p:
            return {"error": "join"}
        entry = pixel_entry(p)
        if path == "/pixel/bugmake":       # 🛠️ a bug of their own for the class to catch
            return bug_make(p, data)
        if path == "/pixel/arcade":        # 🕹️ make, save, post, play and score Arcade games
            out = arcade_do(p, data)
            if out.get("ok") and data.get("action") not in ("save", "keep", "new", "crash"):
                arcade_changed()            # what the class sees may have changed: pages asking get it all again
            return out
        if path == "/pixel/symbol_race":       # ⌨️ a running total in the teacher's Symbol race
            return symbol_race_hit(p, data)
        if path == "/pixel/symbols":           # ⌨️ a finished Symbol warm-up
            return symbols_done(p, data)
        if path == "/pixel/cpvote":            # 🧩 the class puzzle: which line comes next?
            return class_puzzle_vote(p, data)
        if path == "/pixel/bugvote":           # 🐛 Bug of the day: which line has the bug?
            return bug_day_vote(p, data)
        if path == "/pixel/thanks":            # 🙏 a thank-you for the friend who helped
            return friend_thanks(p, data.get("word"))
        if path == "/pixel/postcard":          # 💌 a tiny program for a friend
            return postcard_post(p, data)
        if path == "/pixel/ask":               # 🙋 ask a friend who finished it, or answer an ask
            return friend_ask(p, data)
        if path == "/pixel/tryline":           # 🧪 one line of Python, tried on its own
            line = data.get("line")
            if not isinstance(line, str) or not line.strip() or "\n" in line or len(line) > pixel.TRY_LINE_MAX:
                return {"error": "Type one line."}
            code = data.get("code")
            entry["tried_line"] = True         # ✨ they keep 🧪 Try a line when Extras is switched off
            return try_line(line, code if isinstance(code, str) and len(code) <= pixel.MAX_CODE else "")
        if path == "/pixel/class_mission":     # ✍️ make a class mission from a Free stage show
            return kid_mission_new(p, data)
        if path == "/pixel/vote":          # ⭐ a star for a friend's drawing, or taken back
            return gallery_vote(p, data.get("work"), bool(data.get("on")))
        if path == "/pixel/checkin":       # 💛 how a student feels today, for the teacher's eyes only
            feel = data.get("feel")
            if feel not in pixel.CHECKIN_FEELS:
                return {"error": "bad"}
            entry["checkin"] = {"day": pixel_day_name(), "feel": feel, "at": int(time.time())}
            pixel_save_soon()
            return {"ok": True}
        if path == "/pixel/news" and data.get("prizes"):     # 🎁 the card of what they'd already won is seen
            entry["prize_hello"] = True
            save_state()
            return {"ok": True}
        if path == "/pixel/news" and data.get("magic"):      # 🪄 and the one of the magic they'd already won
            entry["magic_hello"] = True
            save_state()
            return {"ok": True}
        if path == "/pixel/news":          # ✨ the one-time "New!" card is seen: never show it again
            if entry.get("news", 0) < pixel.NEWS:
                entry["news"] = pixel.NEWS
                save_state()
            return {"ok": True}
        if path == "/pixel/spin":          # 🎡 a level up's prize wheel
            return pixel_spin(p)
        if path == "/pixel/quiz":          # 🔮 Pip's Quiz: today's questions, or one answer
            return pixel_quiz(p, data)
        if path == "/pixel/check":         # 🔮 Pip's check: every few missions, before the next one opens
            return pixel_check(p, data)
        if path == "/pixel/save":
            pixel_day_touch(p)
            was = {d["key"] for d in entry["drawings"]}
            raw = data.get("drawing")
            before = next((d for d in entry["drawings"] if isinstance(raw, dict) and d["key"] == raw.get("key")), None)
            error = pixel.save_drawing(entry["drawings"], data.get("drawing"))
            if error:
                return {"error": error}
            saved = entry["drawings"][0]
            if saved["key"] not in was:          # a brand new drawing, not an autosave of one being changed
                day, kid = pixel_day(), pixel_day_kid(p)
                day["drawings"] += 1
                kid["drawings"] += 1
                if day["first_drawing"] is None:
                    day["first_drawing"] = {"pid": p["id"]}
            earned = []
            if len(saved["frames"]) >= 2:
                pixel_badge(p, "artist", earned)
            coins = pixel_draw_pay(p, before, saved)
            pixel_save_soon()
            if coins:
                return {"ok": True, "badges": earned, "coins": coins, "lv": pixel_level_view(entry)}
            return {"ok": True, "badges": earned}
        if path == "/pixel/delete":
            key = data.get("key")
            pixel.delete_drawing(entry["drawings"], key)
            entry["things"].pop(key, None)
            room_unplace(lambda r: r["owner"] == p["id"] and r["key"] == key)
            if entry.get("home"):
                home_unplace(p, lambda r: r["key"] == key)
            tree_unhang(lambda r: r["owner"] == p["id"] and r["key"] == key)
            pixel_save_soon()
            return {"ok": True}
        if path == "/pixel/pal":
            key = data.get("key")
            if key != "pip" and not any(d["key"] == key for d in entry["drawings"]):
                return {"error": "No such drawing."}
            entry["pal"] = key
            pixel_save_soon()
            return {"ok": True, "state": pixel_state(p)}
        if path == "/pixel/room/do":
            return room_do(p, data)
        if path == "/pixel/thing/save":
            return thing_save(p, data)
        if path == "/pixel/made/code":
            return made_code_save(p, data)
        if path == "/pixel/free/shows":       # 📼 My shows: keep this one and start a new one, open one, or delete one
            if not pixel_free_open(entry):
                return {"error": "🔒 The Free stage opens with My Move."}
            shows, action, at = entry["free_shows"], data.get("action"), data.get("at")
            mine = code_in(data)[:pixel.MAX_CODE]
            if action == "new":
                if mine.strip() and mine not in shows:
                    if len(shows) >= FREE_SHOWS:
                        return {"error": f"You've kept {FREE_SHOWS} shows. Delete one to keep this one too."}
                    shows.insert(0, mine)
                entry["free_code"] = ""
            elif action == "save":              # the show being made, before 🎤 Show my friends
                entry["free_code"] = mine
            elif action in ("open", "delete") and type(at) is int and 0 <= at < len(shows):
                picked = shows.pop(at)
                if action == "open":
                    if mine.strip() and mine not in shows:
                        shows.insert(at, mine)          # the show they were making takes its place: nothing is lost
                    entry["free_code"] = picked
            else:
                return {"error": "bad"}
            pixel_save_soon()
            return {"ok": True, "shows": list(shows), "code": entry["free_code"]}
        if path == "/pixel/move/name":
            if not entry["move"] or data.get("name") not in pixel.MOVE_NAMES:
                return {"error": "bad"}
            entry["move"]["title"] = data["name"]
            pixel_save_soon()
            return {"ok": True, "state": pixel_state(p)}
        if path == "/pixel/game":
            earned = []
            if data.get("game") == "alive":
                pixel_badge(p, "alive", earned)
            pixel_save_soon()
            return {"ok": True, "badges": earned}
        pal = pixel_pal(entry)
        code = code_in(data)[:pixel.MAX_CODE + 1]
    if path == "/pixel/thing/try":           # runs outside the lock, like a mission
        with lock:
            made = made_item(entry, data.get("key"))
            drawing = made_pal(made["art"]) if made and made["kind"] == "home" else \
                next((d for d in entry["drawings"] if d["key"] == data.get("key")), None)
        clicks = data.get("clicks")
        if not drawing or not isinstance(clicks, int) or isinstance(clicks, bool):
            return {"error": "bad"}
        return pixel.run_thing(code, drawing, clicks, seed=clicks)
    if path == "/pixel/market/try":           # 🛒 try a coded thing at a stall before buying it
        with lock:
            t = next((x for _, x in market_items() if x["sale"]["id"] == data.get("sale")), None)
            code = t and (t.get("kind") == "home") and t.get("code")
            art = t and t["art"]
        clicks = data.get("clicks")
        if not code or not isinstance(clicks, int) or isinstance(clicks, bool):
            return {"error": "bad"}
        return pixel.run_thing(code, made_pal(art), max(1, min(clicks, 99)), seed=clicks)
    if path == "/pixel/poke":                 # a click on your pal after a show: nothing is kept or paid
        key, events = str(data.get("level", "")), data.get("events")
        if isinstance(data.get("clicks"), int) and not isinstance(data.get("clicks"), bool):
            events = ["click"] * max(1, min(data["clicks"], pixel.MAX_EVENTS))
        if not isinstance(events, list) or not events or not all(isinstance(e, str) for e in events):
            return {"error": "bad"}
        with lock:
            if not pixel_is_open(entry, key):
                return {"error": "🔒 That mission isn't open yet."}
            commands = pixel.free_commands(pixel.LEVEL_ORDER[pixel_frontier(entry)]) if key == "free" else pixel.commands_for(key)
            setup = pixel.free_setup(pixel_stars(entry)) if key == "free" else pixel.LEVEL_BY_KEY[key].get("setup")
        seed = data.get("seed")
        seed = seed % 10 ** 7 if isinstance(seed, int) and not isinstance(seed, bool) else 0
        return pixel.poke(code, pal, events, commands, seed=seed, setup=setup)
    if path in ("/pixel/try", "/pixel/picked"):       # 💡 nothing is paid, and nothing here counts as a run or a miss
        key, n = str(data.get("level", "")), data.get("n")
        with lock:
            if key == "free" or not pixel_is_open(entry, key):
                return {"error": "🔒 That mission isn't open yet."}
            meaning = pixel_meaning(entry, key)
            if path == "/pixel/picked":
                pick = meaning.get("pick")
                if not pick or type(n) is not int or not 0 <= n < 2:
                    return {"error": "bad"}
                pixel_grasp_note(entry, key, "pick", n == pick["right"])
                entry["active"] = int(time.time())
                pixel_save_soon()
                return {"ok": True}
            card = meaning.get("try_first")
            if not card or type(n) is not int or not 0 <= n < len(card["choices"]):
                return {"error": "bad"}
            entry["active"] = int(time.time())
        return pixel_grasp.try_run(key, n, pal, random.randrange(10 ** 6))
    if path == "/pixel/run":
        key = str(data.get("level", ""))
        with lock:
            xm = xmas_open(data.get("xmas")) if key == "free" else None       # 🎄 a Christmas mission
            allowed = bool(xm) or pixel_is_open(entry, key)
        if not allowed:
            return {"error": "🔒 That mission isn't open yet."}
        if key == "free":     # no stars and nothing to win: just keep the code
            with lock:
                off = show_off_open(entry, data.get("show_off"))          # 🏗️ unless it's a Show it off build
                made = None if off else kid_mission_open(p, data.get("class_mission"))      # ✍️ or a classmate's mission
                goals = [(pixel.SHOW_OFF[off][0], pixel.SHOW_OFF[off][1], None)] if off else \
                    [(pixel.KID_CHECKS[c][0], pixel.KID_CHECKS[c][1], None) for c in made["checks"]] if made else []
                lv = dict(pixel.FREE, commands=pixel.free_commands(pixel.LEVEL_ORDER[pixel_frontier(entry)]),
                          setup=pixel.free_setup(pixel_stars(entry)), goals=goals)
                if xm:        # 🎄 its own goals and commands, and every place open for scene()
                    lv = dict(pixel.FREE, commands=pixel.xmas_commands(pixel.LEVEL_ORDER[pixel_frontier(entry)]), goals=xm["goals"])
            out = pixel.run_level(lv, code, pal, seed=random.randrange(10 ** 6))
            with lock:
                if xm:
                    entry.setdefault("xmas_code", {})[xm["key"]] = code[:pixel.MAX_CODE]
                else:
                    entry["free_code"] = code[:pixel.MAX_CODE]
                entry["free_runs"] += 1
                entry["active"] = int(time.time())
                earned, caught = [], {}
                if entry.get("free_error") and not out["error"]:      # 🫙 bugs get caught on the Free stage too
                    bug_catch(p, pixel_bugs.kind(entry["free_error"]), caught, earned)
                entry["free_error"] = out["error"] or ""
                if not out["error"] and len(out["steps"]) >= FREE_FEED_STEPS:
                    pixel_badge(p, "show", earned)
                # A real show tells the class, now and then, on the projector's list of moments.
                if not out["error"] and len(out["steps"]) >= FREE_FEED_STEPS \
                        and time.time() - entry.get("free_fed", 0) >= FREE_FEED_GAP:
                    entry["free_fed"] = int(time.time())
                    pixel_feed_add(f"🎬 {hang_name(p)} made a show on the Free stage")
                built, solved = show_off_won(p, off, out), kid_mission_won(p, made, out)
                merry = xmas_won(p, xm, out)
                pixel_show_add(p, "free", code, out, {}, show_off=off if off and not out["error"] and out["stars"][0] else None)
                pixel_save_soon()
                rewards = dict(caught, badges=earned) if earned or caught else {}
                rewards = dict(rewards, xmas=merry) if merry else rewards
                rewards = dict(rewards, show_off=built) if built else rewards
                return dict(out, rewards=dict(rewards, class_mission=solved) if solved else rewards, state=pixel_state(p), bug=bug_named(out))
        lv = pixel.LEVEL_BY_KEY[key]
        out = pixel.run_level(lv, code, pal, surprise=random.randrange(1000, 10 ** 6))
        with lock:
            if data.get("by_order") is True:          # 🧩 a show from Lines in order: counted per day for the teacher
                days = entry.setdefault("order_days", {})
                days[pixel_day_name()] = days.get(pixel_day_name(), 0) + 1
                for old in sorted(days)[:-14]:
                    del days[old]
            rewards = pixel_record(p, key, code[:pixel.MAX_CODE], out, data.get("guess"), data.get("fixing"),
                                   data.get("eased"))
            typo_count(p, out)
            pixel_show_add(p, key, code, out, rewards)
            pixel_save_soon()
            return dict(out, rewards=rewards, state=pixel_state(p), bug=bug_named(out), can_ask=friend_can_ask(p, key))
    return {"error": "not found"}


# ---------------------------------------------------------------------------
# Cake Shop (cake.py): customers order cakes and students bake them with
# Python at /cake. The projector shows the class shop window at /cake/show,
# and the teacher's overview is /cake/teacher.
#
# Stars unlock toppings, special frostings and the look of the shop; the class
# star meter unlocks the last few for everyone. Studio cakes go in the class
# shop window, where classmates can heart them and remix their recipes.
# ---------------------------------------------------------------------------
SHOP_NAME_MAX = 30
CAKE_TITLE_MAX = 30
THEME_MAX = 60
cake_feed = []                       # the class's recent moments, for the projector
cake_class = {"theme": "", "open": 0}   # the window theme, and levels opened for everyone
cake_last = {}                       # 🎂 id -> the newest bake, for the Pixel Pals projector (memory only)
CAKE_SHOW_STEPS = 300               # a bake longer than this plays its start, then shows the finished cake

CAKE_BADGES = {
    "first": ("🎂", "First Customer", "Make a customer happy"),
    "loop": ("🔁", "Loop Baker", "Make a customer happy using a for loop"),
    "if": ("🔀", "Decision Maker", "Make a customer happy using an if"),
    "list": ("📋", "List Maker", "Make a customer happy using a list you made"),
    "fstring": ("✍️", "Word Wizard", "Make a customer happy using an f-string"),
    "def": ("📖", "Recipe Writer", "Make a customer happy with a recipe you made with def"),
    "print": ("🔬", "Taste Tester", "Make a customer happy with print() in your code"),
    "fixer": ("🐛", "Bug Squasher", "Fix a code error, then make the customer happy"),
    "grit": ("💪", "Never Give Up", "Make a customer happy after 5 bakes that didn't"),
    "triple": ("🌟", "Triple Star", "Earn all three stars in one bake"),
    "artist": ("🎨", "Artist", "Earn the own-touch star on 5 levels"),
    "dragon": ("🐉", "Dragon Tamer", "Light all 100 of Ember's candles"),
    "window": ("🪟", "Window Display", "Put a cake in the shop window"),
    "loved": ("💖", "Crowd Pleaser", "Get 5 hearts on your shop window cake"),
    "kind": ("💌", "Kind Critic", "Heart 5 cakes in the shop window"),
    "starbaker": ("🏆", "Star Baker", "Make all 5 Bake-Off customers happy at once"),
}
for _ci, _ch in enumerate(cake.CHAPTERS[:-1]):
    _n = 3 * sum(1 for _lv in cake.LEVELS if _lv["chapter"] == _ci)
    CAKE_BADGES["master_" + _ch["key"]] = (
        "🏅", f"{_ch['name']} Master", f"Earn all {_n} stars in {_ch['name']}")
CAKE_CLASS_GOALS = sorted({u["class"] for u in cake.UNLOCKS if "class" in u})


def cake_entry(p):
    entry = p.setdefault("cake", {})
    for key, value in (("shop", ""), ("solved", {}), ("stars", {}), ("code", {}),
                       ("runs", {}), ("hints", {}), ("badges", []), ("misses", {}),
                       ("errored", {}), ("unlocked", 0), ("active", None),
                       ("look", {"stand": "plate", "wallpaper": "strawberry"}),
                       ("studio", ""), ("window", None), ("last_error", ""),
                       ("bake_off", 0)):
        entry.setdefault(key, value)
    return entry


def cake_public(p):
    """A name for a student's shop window cake that isn't their login id."""
    return "w%08x" % zlib.crc32(("cake:" + p["id"]).encode())


def cake_frontier(p):
    """Index in cake.LEVEL_ORDER of the furthest level this student may open:
    the first one they haven't solved, counting from the one the teacher
    opened, so baking it goes on even with skipped levels behind."""
    entry = cake_entry(p)
    last = len(cake.LEVEL_ORDER) - 1
    if is_ej(p):
        return last
    start = min(max(entry["unlocked"], cake_class.get("open", 0)), last)
    return next((i for i in range(start, last + 1)
                 if cake.LEVEL_ORDER[i] not in entry["solved"]), last)


def cake_open(p, key):
    return key in cake.LEVEL_ORDER and cake.LEVEL_ORDER.index(key) <= cake_frontier(p)


def cake_star_count(entry):
    return sum(sum(v) for v in entry["stars"].values())


def cake_class_stars():
    return sum(cake_star_count(cake_entry(q)) for q in players.values() if q.get("cake"))


def cake_unlocked(entry):
    return cake.open_unlocks(cake_star_count(entry), cake_class_stars())


def cake_pantry(entry):
    opened = cake_unlocked(entry)
    return [dict(u, name=cake.unlock_name(u), open=(u["kind"], u["key"]) in opened)
            for u in cake.UNLOCKS]


def cake_feed_add(text):
    cake_feed.append({"at": int(time.time()), "text": text})
    del cake_feed[:-40]


def cake_state(p):
    """Everything the student page needs: chapters and levels with stars,
    badges, the pantry of unlocks and the look of their shop."""
    entry = cake_entry(p)
    frontier = cake_frontier(p)
    chapters = []
    for ci, ch in enumerate(cake.CHAPTERS):
        chapters.append(dict(ch, levels=[
            {"key": lv["key"], "name": lv["name"],
             "face": lv["customers"][0]["face"] if lv["customers"] else "🏆",
             "solved": lv["key"] in entry["solved"],
             "stars": entry["stars"].get(lv["key"], [False] * 3),
             "open": cake.LEVEL_ORDER.index(lv["key"]) <= frontier}
            for lv in cake.LEVELS if lv["chapter"] == ci]))
    window = entry["window"]
    return {"you": {"name": p["name"], "shop": entry["shop"]},
            "chapters": chapters, "current": cake.LEVEL_ORDER[frontier],
            "total_stars": cake_star_count(entry),
            "max_stars": 3 * len(cake.LEVEL_ORDER),
            "badges": [{"key": k, "icon": b[0], "name": b[1], "how": b[2],
                        "earned": k in entry["badges"]}
                       for k, b in CAKE_BADGES.items()],
            "look": entry["look"], "pantry": cake_pantry(entry),
            "studio": entry["studio"] or cake.STUDIO_STARTER,
            "window": {"title": window["title"], "hearts": len(window["hearts"]),
                       "hidden": window.get("hidden", False)} if window else None,
            "theme": cake_class["theme"],
            "class": {"stars": cake_class_stars(), "goals": CAKE_CLASS_GOALS},
            # 🎨 A Pixel Pals student's pal works behind the counter as the baker
            "baker": pixel.wear_cut(pixel_pal(pixel_entry(p))) if p.get("pixel") else None}


def cake_palette():
    return {"flavours": cake.FLAVOURS, "colours": cake.COLOURS,
            "specials": cake.SPECIALS, "toppings": cake.TOPPINGS,
            "stands": cake.STANDS, "wallpapers": cake.WALLPAPERS,
            "ideas": cake.STUDIO_IDEAS}


def cake_level(p, key):
    """One level as the student sees it before baking: the customers, their
    tickets, the house rules, the Chef's tip and the goals."""
    lv = cake.LEVEL_BY_KEY[key]
    entry = cake_entry(p)
    bake_off = lv.get("bake_off", False)
    customers = cake.customers_for(lv, 0)
    return {"key": key, "name": lv["name"], "chapter": cake.CHAPTERS[lv["chapter"]],
            "tip": lv["tip"], "rules": lv.get("rules", []),
            "starter": lv["starter"], "code": entry["code"].get(key, ""),
            "hints": lv["hints"][:entry["hints"].get(key, 0)],
            "hint_count": len(lv["hints"]), "goals": cake.goals(lv),
            "stars": entry["stars"].get(key, [False] * 3),
            "solved": key in entry["solved"], "bake_off": bake_off,
            "commands": lv["commands"],
            "new": [c for c in lv["commands"] if cake.COMMAND_CHAPTER[c] == lv["chapter"]],
            "customers": [{"name": c["name"], "face": c["face"], "says": c["says"],
                           "ticket": c.get("ticket"),
                           "checklist": None if c.get("ticket") else cake.checklist(c["want"])}
                          for c in customers]}


def cake_code_features(code):
    """Which Python a program uses, for the coding badges."""
    found = code_features(code) - {"while", "def"}
    try:
        nodes = list(ast.walk(ast.parse(code)))
    except SyntaxError:
        return found
    if any(isinstance(n, ast.List) for n in nodes):
        found.add("list")
    if any(isinstance(n, ast.JoinedStr) and any(isinstance(v, ast.FormattedValue)
                                                for v in n.values) for n in nodes):
        found.add("fstring")
    return found


def cake_record(p, key, code, results):
    """Save a bake and work out everything it earned."""
    entry = cake_entry(p)
    lv = cake.LEVEL_BY_KEY[key]
    entry["code"][key] = code
    entry["runs"][key] = entry["runs"].get(key, 0) + 1
    entry["active"] = int(time.time())
    before_open = cake_unlocked(entry)
    before_stars = cake_star_count(entry)
    earned = []

    def badge(k):
        if k not in entry["badges"]:
            entry["badges"].append(k)
            icon, name, how = CAKE_BADGES[k]
            earned.append({"icon": icon, "name": name, "how": how})
            cake_feed_add(f"{icon} {p['name']} earned {name}")

    run_stars = cake.stars(lv, results, code)
    happy = sum(r["happy"] for r in results)
    stars = [a or b for a, b in zip(entry["stars"].get(key, [False] * 3), run_stars)]
    entry["stars"][key] = stars
    new_stars = cake_star_count(entry) - before_stars
    first_time = run_stars[0] and key not in entry["solved"]
    if run_stars[0]:
        entry["solved"].setdefault(key, int(time.time()))
    if lv.get("bake_off"):
        entry["bake_off"] = max(entry["bake_off"], happy)
    if first_time:
        face = results[0]["face"] if len(results) == 1 else "🎉"
        who = results[0]["name"] if len(results) == 1 else f"every customer at {lv['name']}"
        cake_feed_add(f"{face} {p['name']} made {who} happy")

    if run_stars[0]:
        badge("first")
        for feature in sorted(cake_code_features(code)):
            badge(feature)
        if any(r["own_function"] for r in results):
            badge("def")
        if entry["errored"].get(key):
            badge("fixer")
        if entry["misses"].get(key, 0) >= 5:
            badge("grit")
        if key == "2a":
            badge("dragon")
        entry["misses"][key] = 0
    else:
        entry["misses"][key] = entry["misses"].get(key, 0) + 1
    errors = [r["error"] for r in results if r.get("error")]
    entry["errored"][key] = bool(errors)
    entry["last_error"] = errors[0] if errors else ""
    if all(run_stars):
        badge("triple")
        if lv.get("bake_off"):
            badge("starbaker")
        cake_feed_add(f"🌟 {p['name']} earned all three stars on {lv['name']}")
    touch = [k for k, v in entry["stars"].items()
             if v[1] and cake.LEVEL_BY_KEY[k]["star2"]["kind"] == "touch"]
    if len(touch) >= 5:
        badge("artist")
    for ci, ch in enumerate(cake.CHAPTERS[:-1]):
        if all(all(entry["stars"].get(x["key"], [False])) for x in cake.LEVELS
               if x["chapter"] == ci):
            badge("master_" + ch["key"])
    # 🎂 The projector plays the newest bake: the first customer still waiting, else the first one.
    shown = next((r for r in results if not r["happy"]), results[0]) if results else None
    if shown:
        cake_last[p["id"]] = {"n": cake_last.get(p["id"], {}).get("n", 0) + 1, "level": key,
                              "steps": shown["steps"][:CAKE_SHOW_STEPS], "cake": shown["cake"],
                              "face": shown["face"], "happy": run_stars[0],
                              "plain": sorted({w for v in [shown["name"], *(shown.get("ticket") or {}).values()]
                                               if isinstance(v, str) for w in (v, v.upper())})}
    unlocked = cake_unlocked(entry) - before_open
    # 🪙 A student who plays Pixel Pals gets coins for their pal, as for a mission there:
    # COINS_FIRST for the first happy bake and COINS_STAR for each new star.
    coins = pixel_pay(p, pixel.COINS_FIRST * first_time + pixel.COINS_STAR * new_stars, play=False) \
        if p.get("pixel") and new_stars else 0
    return {"stars": run_stars, "best": stars, "new_stars": new_stars, "coins": coins,
            "happy": happy, "badges": earned, "first": first_time,
            "unlocked": [dict(u, name=cake.unlock_name(u)) for u in cake.UNLOCKS
                         if (u["kind"], u["key"]) in unlocked],
            "total_stars": cake_star_count(entry),
            "misses": entry["misses"].get(key, 0)}


def cake_window(viewer=None, teacher=False):
    """Every cake in the class shop window, newest first. Hidden ones only
    show on the teacher's page."""
    cakes = []
    for q in players.values():
        w = (q.get("cake") or {}).get("window")
        if not w or (w.get("hidden") and not teacher):
            continue
        entry = cake_entry(q)
        cakes.append({"owner": cake_public(q), "baker": q["name"],
                      "shop": entry["shop"] or f"{q['name']}'s Bakery",
                      "title": w["title"], "cake": w["cake"], "code": w["code"],
                      "look": entry["look"], "at": w["at"],
                      "hearts": len(w["hearts"]), "hidden": w.get("hidden", False),
                      "hearted": bool(viewer) and viewer["id"] in w["hearts"],
                      "mine": bool(viewer) and viewer["id"] == q["id"]})
    cakes.sort(key=lambda c: -c["at"])
    return {"theme": cake_class["theme"], "cakes": cakes}


def cake_baker(q, who):
    """🎂 A Pixel Pals student on the Bake tab, for the projector: the customer they're baking for,
    the stars they have there, and their newest cake. Never their code or what went wrong."""
    entry, last = cake_entry(q), cake_last.get(q["id"])
    key = last["level"] if last else cake.LEVEL_ORDER[cake_frontier(q)]
    lv = cake.LEVEL_BY_KEY[key]
    face = last["face"] if last else lv["customers"][0]["face"] if lv["customers"] else "🏆"
    bake = None
    if last:      # words written on the cake are covered, as in shows, unless they're from the ticket or the teacher lets words show

        def cover(text):
            return text if text in last["plain"] or pixel_room["words"] and pixel.made_name_ok(str(text)) else "..."
        bake = {"n": last["n"], "happy": last["happy"],
                "steps": [dict(s, arg=cover(s["arg"])) if s["do"] == "write" else s for s in last["steps"]],
                "cake": [dict(t, text=cover(t["text"])) if t.get("text") else t for t in last["cake"]]}
    return {"who": who, "name": hang_name(q), "level": lv["name"], "face": face, "stand": entry["look"]["stand"],
            "stars": entry["stars"].get(key, [False] * 3), "bake": bake}


def cake_owner(public):
    return next((q for q in players.values()
                 if q.get("cake") and cake_public(q) == public), None)


def cake_overview():
    """The teacher's page and the projector: where everyone is, who's stuck,
    their last error, the class star meter and the recent moments."""
    rows = []
    for q in players.values():
        if not q.get("cake"):
            continue
        entry = cake_entry(q)
        frontier = cake_frontier(q)
        key = cake.LEVEL_ORDER[frontier]
        lv = cake.LEVEL_BY_KEY[key]
        rows.append({"id": q["id"], "name": q["name"],
                     "shop": entry["shop"] or f"{q['name']}'s Bakery",
                     "level": key, "level_name": lv["name"], "at": frontier,
                     "chapter": cake.CHAPTERS[lv["chapter"]]["name"],
                     "solved": len(entry["solved"]), "stars": cake_star_count(entry),
                     "badges": len(entry["badges"]),
                     "runs_here": entry["runs"].get(key, 0),
                     "misses": entry["misses"].get(key, 0),
                     "hints": sum(entry["hints"].values()),
                     "last_error": entry["last_error"],
                     "window": bool(entry["window"]),
                     "active": entry["active"]})
    rows.sort(key=lambda x: (x["at"], -x["misses"], x["name"].lower()))
    return {"students": rows, "levels": len(cake.LEVEL_ORDER),
            "level_names": {lv["key"]: lv["name"] for lv in cake.LEVELS},
            "class": {"stars": cake_class_stars(), "goals": CAKE_CLASS_GOALS,
                      "unlocks": [dict(u, name=cake.unlock_name(u))
                                  for u in cake.UNLOCKS if "class" in u]},
            "theme": cake_class["theme"], "feed": cake_feed[-12:]}


def cake_teacher(data):
    """Teacher actions on /cake/teacher (they need the admin key)."""
    action = data.get("action")
    if action == "theme":
        cake_class["theme"] = str(data.get("theme", "")).strip()[:THEME_MAX]
        if cake_class["theme"]:
            cake_feed_add(f"🪟 New shop window theme: {cake_class['theme']}")
        return {"ok": True}
    if action in ("hide", "show"):
        q = cake_owner(str(data.get("owner", "")))
        if not q or not cake_entry(q)["window"]:
            return {"error": "No such cake."}
        cake_entry(q)["window"]["hidden"] = action == "hide"
        return {"ok": True}
    if action == "unlock":
        to = cake.LEVEL_ORDER.index(data.get("level")) if data.get("level") in \
            cake.LEVEL_ORDER else len(cake.LEVEL_ORDER) - 1
        if data.get("everyone"):
            # Everyone, including students who haven't opened the shop yet.
            cake_class["open"] = max(cake_class.get("open", 0), to)
            return {"ok": True}
        q = players.get(str(data.get("id", "")))
        if not q:
            return {"error": "No such student."}
        entry = cake_entry(q)
        entry["unlocked"] = max(entry["unlocked"], to)
        return {"ok": True}
    return {"error": "Unknown action."}


def load(path):
    with open(path, "rb") as f:
        return f.read()


STARTED = time.time()


def out_of_date():
    """The files changed since this server started. It keeps its pages and
    rules from then, so an update shows up only after a restart."""
    folder = os.path.dirname(os.path.abspath(__file__))
    names = {page[0] for page in PAGES.values()} | {"server.py", "planet.py", "planet_team.py", "planet_farm.py"}
    return sorted(name for name in names if os.path.getmtime(os.path.join(folder, name)) > STARTED)


PAGES = {
    "/": ("studio.html", "text/html; charset=utf-8"),
    "/classic": ("game.html", "text/html; charset=utf-8"),
    "/arena": ("arena.html", "text/html; charset=utf-8"),
    "/cycles": ("cycles.html", "text/html; charset=utf-8"),
    "/cycles/show": ("cycles_show.html", "text/html; charset=utf-8"),
    "/planet": ("planet.html", "text/html; charset=utf-8"),
    "/planet/teacher": ("planet_teacher.html", "text/html; charset=utf-8"),
    "/planet/show": ("planet_show.html", "text/html; charset=utf-8"),
    "/planet/render.js": ("planet_render.js", "text/javascript; charset=utf-8"),
    "/planet/replay.js": ("planet_replay.js", "text/javascript; charset=utf-8"),
    "/planet/map.js": ("planet_map.js", "text/javascript; charset=utf-8"),
    "/planet/halloween.js": ("planet_halloween.js", "text/javascript; charset=utf-8"),
    "/planet/lounge.js": ("planet_lounge.js", "text/javascript; charset=utf-8"),
    "/planet/lounge/watch": ("planet_lounge_watch.html", "text/html; charset=utf-8"),
    "/planet/team.js": ("planet_team.js", "text/javascript; charset=utf-8"),
    "/planet/team/watch": ("planet_team_watch.html", "text/html; charset=utf-8"),
    "/planet/race": ("planet_race.html", "text/html; charset=utf-8"),
    "/planet/predict": ("planet_predict.html", "text/html; charset=utf-8"),
    "/planet/predict.js": ("planet_predict.js", "text/javascript; charset=utf-8"),
    "/planet/farm": ("planet_farm.html", "text/html; charset=utf-8"),
    "/planet/farm.js": ("planet_farm.js", "text/javascript; charset=utf-8"),
    "/planet/farm/yard.js": ("planet_farm_yard.js", "text/javascript; charset=utf-8"),
    "/cake": ("cake.html", "text/html; charset=utf-8"),
    "/cake/teacher": ("cake_teacher.html", "text/html; charset=utf-8"),
    "/cake/show": ("cake_show.html", "text/html; charset=utf-8"),
    "/cake/render.js": ("cake_render.js", "text/javascript; charset=utf-8"),
    "/cake/page.js": ("cake_page.js", "text/javascript; charset=utf-8"),
    "/pixel": ("pixel.html", "text/html; charset=utf-8"),
    "/pixel/teacher": ("pixel_teacher.html", "text/html; charset=utf-8"),
    "/pixel/book": ("pixel_book.html", "text/html; charset=utf-8"),
    "/pixel/yearbook": ("pixel_yearbook.html", "text/html; charset=utf-8"),
    "/pixel/strips": ("pixel_strips.html", "text/html; charset=utf-8"),
    "/pixel/show": ("pixel_show.html", "text/html; charset=utf-8"),
    "/pixel/arcade/frame": ("pixel_arcade_frame.html", "text/html; charset=utf-8"),
    "/pixel/art.js": ("pixel_art.js", "text/javascript; charset=utf-8"),
    "/pixel/items.js": ("pixel_items.js", "text/javascript; charset=utf-8"),
    "/pixel/rig.js": ("pixel_rig.js", "text/javascript; charset=utf-8"),
    "/pixel/stage.js": ("pixel_stage.js", "text/javascript; charset=utf-8"),
    "/pixel/gallery.js": ("pixel_gallery.js", "text/javascript; charset=utf-8"),
    "/pixel/paint.js": ("pixel_paint.js", "text/javascript; charset=utf-8"),
    "/pixel/studio.js": ("pixel_studio.js", "text/javascript; charset=utf-8"),
    "/pixel/life.js": ("pixel_life.js", "text/javascript; charset=utf-8"),
    "/pixel/hangout.js": ("pixel_hangout.js", "text/javascript; charset=utf-8"),
    "/pixel/room.js": ("pixel_room.js", "text/javascript; charset=utf-8"),
    "/pixel/photo.js": ("pixel_photo.js", "text/javascript; charset=utf-8"),
    "/pixel/island.js": ("pixel_island.js", "text/javascript; charset=utf-8"),
    "/pixel/make.js": ("pixel_make.js", "text/javascript; charset=utf-8"),
    "/pixel/pets.js": ("pixel_pets.js", "text/javascript; charset=utf-8"),
    "/pixel/prizes.js": ("pixel_prizes.js", "text/javascript; charset=utf-8"),
    "/pixel/grasp.js": ("pixel_grasp.js", "text/javascript; charset=utf-8"),
    "/pixel/check.js": ("pixel_check.js", "text/javascript; charset=utf-8"),
    "/pixel/joy.js": ("pixel_joy.js", "text/javascript; charset=utf-8"),
    "/pixel/quest.js": ("pixel_quest.js", "text/javascript; charset=utf-8"),
    "/pixel/magic.js": ("pixel_magic.js", "text/javascript; charset=utf-8"),
    "/pixel/park.js": ("pixel_park.js", "text/javascript; charset=utf-8"),
    "/pixel/bolt.js": ("pixel_bolt.js", "text/javascript; charset=utf-8"),
    "/pixel/power.js": ("pixel_power.js", "text/javascript; charset=utf-8"),
    "/pixel/extras.js": ("pixel_extras.js", "text/javascript; charset=utf-8"),
    "/pixel/codebar.js": ("pixel_codebar.js", "text/javascript; charset=utf-8"),
    "/pixel/tickets.js": ("pixel_tickets.js", "text/javascript; charset=utf-8"),
    "/pixel/postcards.js": ("pixel_postcards.js", "text/javascript; charset=utf-8"),
    "/pixel/bugs.js": ("pixel_bugs.js", "text/javascript; charset=utf-8"),
    "/pixel/arcade.js": ("pixel_arcade.js", "text/javascript; charset=utf-8"),
    "/pixel/breather.js": ("pixel_breather.js", "text/javascript; charset=utf-8"),
    "/pixel/symbols.js": ("pixel_symbols.js", "text/javascript; charset=utf-8"),
    "/pixel/journey.js": ("pixel_journey.js", "text/javascript; charset=utf-8"),
    "/pixel/order.js": ("pixel_order.js", "text/javascript; charset=utf-8"),
    "/pixel/readcode.js": ("pixel_readcode.js", "text/javascript; charset=utf-8"),
    "/pixel/timer.js": ("pixel_timer.js", "text/javascript; charset=utf-8"),
    "/pixel/vote.js": ("pixel_vote.js", "text/javascript; charset=utf-8"),
    "/pixel/checkin.js": ("pixel_checkin.js", "text/javascript; charset=utf-8"),
    "/pixel/games.js": ("pixel_games.js", "text/javascript; charset=utf-8"),
    "/pixel/prophunt.js": ("pixel_prophunt.js", "text/javascript; charset=utf-8"),
    "/pixel/page.js": ("pixel_page.js", "text/javascript; charset=utf-8"),
    "/leaderboard": ("leaderboard.html", "text/html; charset=utf-8"),
    "/screen": ("screen.html", "text/html; charset=utf-8"),
    "/admin": ("admin.html", "text/html; charset=utf-8"),
}
STATIC = {p: load(f) for p, (f, _) in PAGES.items()}
PYODIDE_CACHE = {}         # name -> (bytes, gzipped bytes) of the Arcade's backup Python, read on first ask
SANDBOXED = {"/pixel/arcade/frame"}     # served with a CSP sandbox, so they never share the class's origin
# Each page squeezed once, and a tag for it, so a reload with nothing new downloads nothing.
STATIC_GZ = {p: gzip.compress(body, 9) for p, body in STATIC.items()}
STATIC_TAG = {p: '"' + hashlib.sha1(body).hexdigest()[:16] + '"' for p, body in STATIC.items()}
SQUEEZE_FROM = 1400       # answers smaller than one network packet go as they are


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the console quiet

    def _send(self, code, body, ctype="application/json", squeezed=None, tag=None, sandbox=False):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, separators=(",", ":")).encode()
        elif isinstance(body, str):
            body = body.encode()
        gz = "gzip" in self.headers.get("Accept-Encoding", "")
        if gz and squeezed is None and len(body) >= SQUEEZE_FROM:
            squeezed = gzip.compress(body, 5)
        if gz and squeezed is not None:
            body = squeezed
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if sandbox:         # 🕹️ an Arcade game's box: no origin of its own, even opened on its own
            self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        if gz and squeezed is not None:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Vary", "Accept-Encoding")
        if tag:
            self.send_header("ETag", tag)
            self.send_header("Cache-Control", "no-cache")     # check each time; a restarted server with new code sends the new code
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass        # the browser left before the answer arrived (a reload, a closed tab)

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        try:
            data = json.loads(self.rfile.read(length))
        except Exception:
            return {}
        return data if isinstance(data, dict) else {}   # every route reads an object

    def pyodide_get(self, name):
        """A file of the backup Python, to the sealed game box (which has no origin of its own, so it
        needs the CORS header). Read and squeezed once, then kept in memory."""
        if name not in pixel_arcade.PYODIDE_FILES:
            self._send(404, {"error": "not found"})
            return
        if name not in PYODIDE_CACHE:
            try:
                with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pyodide", name), "rb") as f:
                    raw = f.read()
            except OSError:
                self._send(404, {"error": "No backup Python here. Run: python3 tools/get_pyodide.py"})
                return
            PYODIDE_CACHE[name] = (raw, gzip.compress(raw, 6))
        raw, squeezed = PYODIDE_CACHE[name]
        gz = "gzip" in self.headers.get("Accept-Encoding", "")
        body = squeezed if gz else raw
        self.send_response(200)
        self.send_header("Content-Type", pixel_arcade.PYODIDE_TYPES[os.path.splitext(name)[1]])
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "public, max-age=86400")
        if gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _this_computer(self):
        """Is this request from the server's own computer (localhost, or its own Wi-Fi address)?"""
        addr = self.client_address[0]
        return addr in LOCAL_ADDRESSES or addr.removeprefix("::ffff:") == get_lan_ip()

    def do_GET(self):
        # 👑 ej's id from any other computer is dropped, as if no one had joined.
        split = urlsplit(self.path)
        query = parse_qs(split.query, keep_blank_values=True)
        if is_ej(players.get(query.get("id", [""])[0])) and not self._this_computer():
            query.pop("id")
            self.path = split._replace(query=urlencode(query, doseq=True)).geturl()
        path = self.path.split("?")[0]
        if path in PAGES:
            if self.headers.get("If-None-Match") == STATIC_TAG[path]:
                self.send_response(304)
                self.send_header("ETag", STATIC_TAG[path])
                if path in SANDBOXED:
                    self.send_header("Content-Security-Policy", "sandbox allow-scripts")
                self.end_headers()
                return
            self._send(200, STATIC[path], PAGES[path][1], squeezed=STATIC_GZ[path], tag=STATIC_TAG[path],
                       sandbox=path in SANDBOXED)
            return
        if path == "/state":
            pid = self.path.split("id=")[-1] if "id=" in self.path else ""
            with lock:
                p = players.get(pid)
                self._send(200, state_for(p) if p else {"error": "join"})
            return
        if path == "/scores":
            with lock:
                self._send(200, {"scoreboard": scoreboard(),
                                 "online": len(players),
                                 "worlds": [{"name": w["name"],
                                             "count": len(w["mazes"])}
                                            for w in WORLDS]})
            return
        if path == "/overview":
            with lock:
                self._send(200, overview())
            return
        if path == "/arena/state":
            query = parse_qs(urlsplit(self.path).query)
            pid = query.get("id", [""])[0]
            key = query.get("league", ["rookie"])[0]
            with lock:
                p = players.get(pid)
                if not p:
                    self._send(200, {"you": None})
                elif not rally_league(key):
                    self._send(200, {"error": "No such league."})
                else:
                    self._send(200, rally_state(p, key))
            return
        # Light Cycles replies are built under the lock but sent after it, so
        # a slow Wi-Fi connection never holds up the rest of the class.
        if path in ("/cycles/state", "/cycles/last"):
            pid = parse_qs(urlsplit(self.path).query).get("id", [""])[0]
            with lock:
                p = players.get(pid)
                if path == "/cycles/last":
                    body = json.dumps(cycles_replay(p)).encode()
                else:
                    body = json.dumps(cycles_state(p) if p else {"you": None}).encode()
            self._send(200, body)
            return
        if path == "/planet/report":
            with lock:
                body = json.dumps(planet_report()).encode()
            self._send(200, body)
            return
        if path == "/planet/team":
            self._send(200, team_ask(parse_qs(urlsplit(self.path).query)))
            return
        if path == "/planet/today":
            with lock:
                body = json.dumps(planet_today()).encode()
            self._send(200, body)
            return
        if path == "/planet/predict/view":
            query = parse_qs(urlsplit(self.path).query)
            pid = query.get("id", [""])[0]
            with lock:
                body = json.dumps(dict(predict_view(),
                                       student=predict_public(players.get(pid) if pid else None))).encode()
            self._send(200, body)
            return
        if path == "/planet/race/lineup":
            with lock:
                body = json.dumps(race_lineup()).encode()
            self._send(200, body)
            return
        if path in ("/planet/farm/state", "/planet/farm/visit"):
            query = parse_qs(urlsplit(self.path).query)
            with lock:
                p = players.get(query.get("id", [""])[0])
                body = {"error": "join"} if not p else farm_state(p) if path.endswith("state") \
                    else farm_visit(p, query.get("who", [""])[0])
                body = json.dumps(body).encode()
            self._send(200, body)
            return
        if path == "/planet/lounge":
            query = parse_qs(urlsplit(self.path).query)
            after = query.get("after", [""])[0]
            pid = query.get("id", [""])[0]
            with lock:
                p = players.get(pid)
                body = lounge_view(p, int(after) if after.isdigit() else None) if p or not pid else {"error": "join"}
            self._send(200, body)
            return
        if path in ("/planet/state", "/planet/site", "/planet/overview", "/planet/ping"):
            address = f"http://{get_lan_ip()}:{PORT}/planet" if path == "/planet/overview" else ""
            query = parse_qs(urlsplit(self.path).query)
            pid = query.get("id", [""])[0]
            key = query.get("site", [""])[0]
            with lock:
                p = players.get(pid)
                if path == "/planet/overview":
                    body = dict(planet_class(), address=address, spotlight=planet_spotlight[0],
                                blanks=planet_class_settings["blanks"],
                                coach=planet_class_settings["coach"],
                                together=planet_class_settings["together"],
                                sound=planet_class_settings["sound"],
                                warmup=planet_class_settings["warmup"],
                                notice=planet_notice, day=planet_day_totals(),
                                spin={"n": planet_spin["n"], "id": planet_spin["id"]},
                                race_on_board=planet_race["on_board"],
                                habits=planet_habits(), maker=planet_class_settings["maker"],
                                farm=planet_class_settings["farm"], farms=farm_class(),
                                levels=[{k: x[k] for k in ("key", "name", "by_name", "live", "plays", "wins")}
                                        for x in planet_levels.values()],
                                challenge=planet_challenge(),
                                challenge_sites=[{"key": k, "name": planet.find_site(k)[2]["name"]}
                                                 for k in planet.SITE_ORDER],
                                easy=planet_class_settings["easy"],
                                halloween=planet_class_settings["halloween"],
                                lounge=planet_lounge["open"], team=team_room["open"],
                                out_of_date=out_of_date(), team_level=team_room["mission"].level,
                                predict=predict_room["q"], predict_revealed=predict_room["revealed"],
                                predict_count=len(planet_predict.QUESTIONS),
                                team_rovers=len(set(team_room["mission"].rovers) - {planet_team.HELPER}),
                                team_helper=team_room["helper"],
                                team_vault=team_room["mission"].in_vault(),
                                team_levels=[level["name"] for level in planet_team.LEVELS],
                                team_chapters=[{"name": c["name"], "levels": c["levels"]} for c in planet_team.CHAPTERS],
                                bug_hunts=[{"key": key, "what": what} for key, what, _, _ in planet.BUG_HUNTS])
                elif not p:
                    body = {"you": None}
                elif path == "/planet/ping":
                    # A student page asks now and then: has Halloween night opened
                    # (or closed) for me since the page loaded?
                    planet_playtime(p, query.get("busy", [""])[0] == "1")
                    body = {"halloween": halloween_on(planet_entry(p)),
                            "challenge": (planet_challenge() or {}).get("tag"),
                            "notice": planet_notice, "predict": predict_public(p),
                            "picked": planet_spin["n"] if planet_spin["id"] == p["id"] else 0,
                            "levels": maker_news(p),
                            "lounge": planet_lounge["open"], "team": team_room["open"],
                            "farm": planet_class_settings["farm"]}
                elif path == "/planet/state":
                    body = planet_state(p)
                elif not planet_open(p, key):
                    body = {"error": "🔒 Complete the site before this one "
                                     "to open it."}
                else:
                    body = planet_site(p, key)
                body = json.dumps(body).encode()
            self._send(200, body)
            return
        if path.startswith("/cake/"):
            self.cake_get(path, parse_qs(urlsplit(self.path).query))
            return
        if path.startswith("/pixel/pyodide/"):     # 🕹️ the Arcade's backup copy of Python (tools/get_pyodide.py)
            self.pyodide_get(path[len("/pixel/pyodide/"):])
            return
        if path.startswith("/pixel/"):
            self._send(200, pixel_get(path, parse_qs(urlsplit(self.path).query)))
            return
        if path == "/cycles/board":
            address = f"http://{get_lan_ip()}:{PORT}/cycles"
            with lock:
                body = json.dumps({"board": cycles_board(),
                                   "round": cycles_round["number"],
                                   "address": address}).encode()
            self._send(200, body)
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        data = self._body()
        # 👑 ej's id from any other computer is blanked, so the route answers "join".
        if isinstance(data.get("id"), str) and is_ej(players.get(data["id"])) and not self._this_computer():
            data["id"] = ""
        if self.path == "/join":
            with lock:
                name = clean_player_name(data.get("name", ""))[:20]
                if name.lower() in LOCKED_NAMES and not self._this_computer():   # ej's account: only from here
                    self._send(200, {"error": "That name is taken. Pick another one."})
                    return
                p = find_player_by_name(name) or new_player(name)
                if is_ej(p):
                    pixel_ej_powers(p)     # 👑 every Pixel Pals mission, thing and room (it saves)
                save_state()
                self._send(200, {"id": p["id"], "name": p["name"], "color": p["color"]})
            return
        if self.path == "/run":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                code = code_in(data)
                lang = "cpp" if str(data.get("lang", "")) == "cpp" else "python"
                p["code"] = code[:2000]
                p["lang"] = lang
                out = run_code(p, code, lang)
                save_state()  # persist any new best score and final position
                self._send(200, out)
            return
        if self.path == "/arena/run":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                key = str(data.get("league", "rookie"))
                index = next((i for i, lg in enumerate(RALLY_LEAGUES)
                              if lg["key"] == key), None)
                if index is None or not rally_unlocked(p, index):
                    self._send(200, {"error": "🔒 Get Gold in the league "
                                     "before this one to unlock it."})
                    return
                out = run_arena(p, data.get("code", ""), key)
                save_state()
                self._send(200, out)
            return
        if self.path == "/arena/hint":
            with lock:
                p = players.get(data.get("id"))
                key = str(data.get("league", ""))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                if not rally_league(key):
                    self._send(200, {"error": "No such league."})
                    return
                hints = open_rally_hint(p, key)
                save_state()
                self._send(200, {"hints": hints})
            return
        if self.path == "/cycles/test":
            with lock:
                p = players.get(data.get("id"))
                if p:
                    name, color = p["name"], cycles_color(p)
            if not p:
                self._send(200, {"error": "join"})
                return
            # Race the heats without the lock: other students keep working.
            code = code_in(data)[:cycles.MAX_CODE + 1]
            heats = cycles.practice(code, name, color)
            with lock:
                body = json.dumps(cycles_test(p, code, heats)).encode()
                save_state()
            self._send(200, body)
            return
        if self.path == "/planet/run":
            key = str(data.get("site", ""))
            with lock:
                p = players.get(data.get("id"))
                if p and planet_open(p, key):
                    zi, zone, s = planet.find_site(key)
                    uncharted = key == planet.UNCHARTED["key"]
                    variant = None if uncharted else planet_variant(p, key)
                    if key in planet.NIGHTLY:   # its houses are picked afresh every run
                        variant = dict(variant, seed=random.randrange(1 << 30))
            if not p:
                self._send(200, {"error": "join"})
                return
            if not planet_open(p, key):
                self._send(200, {"error": "🎃 Halloween night is closed now." if key in planet.HALLOWEEN_ORDER
                                 and not halloween_on(planet_entry(p)) else
                                 "🛠 The Class Workshop is closed right now." if key in planet_levels else
                                 "🔒 Complete the site before this one to open it."})
                return
            # Drive without the lock: other students keep working.
            code = code_in(data)[:planet.MAX_CODE + 1]
            if uncharted:
                worlds = planet.UNCHARTED_PLANETS
                runs = [dict(planet.drive(code, w, zone["rules"], zi),
                             map=w["map"], dir=w.get("dir", 1)) for w in worlds]
            else:
                runs = [planet.drive(code, variant, zone["rules"], zi)]
                runs[0]["error"] = planet.kit_error(zone, runs[0]["error"])
                runs[0]["saw"] = planet.saw(s, runs[0])
                # The 🌍 star drives every classmate's planet too: do it here,
                # where it doesn't hold everyone else up.
                if s["bonus"]["kind"] == "everywhere" and runs[0]["reached"]:
                    planet.everywhere(s, code, runs[0])
                # A miss on your own planet that works on a classmate's: often
                # a copied route, so say yours is different.
                if s["per_student"] and not runs[0]["reached"] and runs[0]["explain"] \
                        and "answer" not in variant and not s.get("twin"):
                    planet.elsewhere(s, code, runs[0], planet.variant_index(p["id"], s))
                # 🗺 A twin map too: the mission needs both. The one that missed
                # goes first, so it's what the student (and the class) sees.
                if s.get("twin"):
                    twin = planet.twin_variant(s, planet.variant_index(p["id"], s))
                    mine, other = runs[0], planet.drive(code, twin, zone["rules"], zi)
                    mine.update(map=variant["map"], dir=variant.get("dir", 1), which="yours")
                    other.update(map=twin["map"], dir=twin.get("dir", 1), which="twin")
                    if mine["reached"] and not other["reached"]:
                        runs = [planet.twin_explain(s, other), mine]
                    else:
                        if mine["explain"]:
                            mine["explain"]["next"] = planet.twin_next(s)
                        runs = [mine, other]
                # 📖 A lesson's miss says its one change again.
                if s.get("fix") and not runs[0]["reached"]:
                    if runs[0]["explain"]:
                        runs[0]["explain"]["next"] = s["fix"]
                    elif runs[0]["error"]:
                        runs[0]["error"] += "\n👉 " + s["fix"]
            with lock:
                rewards = planet_record(p, key, code[:planet.MAX_CODE], runs)
                save_state()
                body = json.dumps({"runs": runs, "rewards": rewards,
                                   "ghost": None if uncharted else ghost_for(p, key),
                                   "state": planet_state(p)}).encode()
            self._send(200, body)
            return
        if self.path == "/planet/scout":
            # Driving by hand, to feel the planet: nothing is saved, and the
            # mission only counts when code does it.
            key = str(data.get("site", ""))
            moves = data.get("moves")
            with lock:
                p = players.get(data.get("id"))
                ok = p and planet_open(p, key) and key != planet.UNCHARTED["key"]
                if ok:
                    zi, zone, s = planet.find_site(key)
                    variant = planet_variant(p, key)
            sensors = (zone.get("sensors") or planet.sensors_for(zi)) if ok else ()
            # A list, not a set: a move sent as a list or dict must fail the
            # check, not crash it.
            acts = [f"{a}:{way}" for a in SCOUT_ACTS if a in sensors for way in planet.COMPASS]
            if not ok or not isinstance(moves, list) or \
                    any(m not in planet.COMMANDS and m not in acts for m in moves):
                self._send(200, {"error": "Scouting isn't available here."})
                return
            code = "".join('{}("{}")\n'.format(*m.split(":")) if m in acts else f"{m}()\n"
                           for m in moves[:SCOUT_MAX])
            self._send(200, {"run": planet.drive(code, variant, zone["rules"], zi,
                                                 use_memory=False),
                             "left": SCOUT_MAX - min(len(moves), SCOUT_MAX),
                             "blanks": planet_class_settings["blanks"],
                             "coach": planet_class_settings["coach"]})
            return
        if self.path in ("/planet/maker/save", "/planet/maker/delete"):
            with lock:
                p = players.get(data.get("id"))
                if not p or not planet_class_settings["maker"]:
                    self._send(200, {"error": "The Class Workshop is closed."})
                    return
                key = str(data.get("key"))
                if self.path.endswith("delete"):
                    out = {"error": "That level is someone else's."} \
                        if key in planet_levels and planet_levels[key]["by"] != p["id"] else {}
                    if not out:
                        maker_delete(key)
                else:
                    out = maker_save(p, data)
                save_state()
                self._send(200, dict(out, state=planet_state(p)))
        if self.path == "/planet/rover":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                planet_rover_name(p, data.get("name", ""))
                save_state()
                self._send(200, planet_state(p))
            return
        if self.path == "/planet/together":
            key = str(data.get("site", ""))
            with lock:
                p = players.get(data.get("id"))
                if not p or not planet_open(p, key):
                    self._send(200, {"error": "join"})
                    return
                out = planet_together(p, key)
                save_state()
            self._send(200, out)
            return
        if self.path == "/planet/again":
            key = str(data.get("site", ""))
            with lock:
                p = players.get(data.get("id"))
                if not p or not planet_open(p, key):
                    self._send(200, {"error": "join"})
                    return
                out = planet_again(p, key)
                save_state()
            self._send(200, out)
            return
        if self.path == "/planet/events":
            with lock:
                p = players.get(data.get("id"))
                if p and isinstance(data.get("counts"), dict):
                    planet_events(p, data["counts"])
                    save_state()
            self._send(200, {"ok": True})
            return
        if self.path == "/planet/look":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                look = planet_set_look(p, data)
                save_state()
                self._send(200, {"look": look})
            return
        if self.path == "/planet/predict":
            with lock:
                p = players.get(data.get("id"))
                self._send(200, predict_vote(p, data) if p else {"error": "join"})
            return
        if self.path == "/planet/team":
            with lock:
                p = players.get(data.get("id"))
                self._send(200, team_act(p, data) if p else {"error": "join"})
            return
        if self.path == "/planet/lounge":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                out = lounge_act(p, data)
                if data.get("do") in ("try_show", "keep_show"):
                    save_state()
                self._send(200, out)
            return
        if self.path in ("/planet/farm/run", "/planet/farm/buy"):
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                out = farm_run(p, data) if self.path.endswith("run") else farm_buy(p, data)
                if self.path.endswith("buy") or time.time() - farm_saved[0] > FARM_SAVE:
                    farm_saved[0] = time.time()
                    save_state()
                body = json.dumps(out).encode()
            self._send(200, body)
            return
        if self.path == "/planet/presets":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                out = planet_presets(p, data)
                save_state()
                self._send(200, out)
            return
        if self.path == "/planet/pick":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                entry = planet_entry(p)
                key = str(data.get("key", ""))
                if picks_left(entry) > 0 and key in [c["key"] for c in pick_choices(entry)]:
                    entry.setdefault("picked", []).append(key)
                    save_state()
                self._send(200, planet_state(p))
            return
        if self.path == "/planet/paint":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                out = planet_paint(p, data)
                if data.get("wear"):   # a try runs as they type: kept with the next save
                    save_state()
                self._send(200, out)
            return
        if self.path == "/planet/typing":
            key = str(data.get("site", ""))
            with lock:
                p = players.get(data.get("id"))
                if p and planet_open(p, key):
                    planet_typing(p, key, data.get("code", ""))
                self._send(200, {"ok": True})
            return
        if self.path == "/planet/functions":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                entry = planet_entry(p)
                error = None
                if "remove" in data:
                    entry["functions"] = [f for f in entry["functions"]
                                          if f["name"] != data["remove"]]
                else:
                    error = planet_save_function(p, data.get("code", ""))
                save_state()
                self._send(200, {"error": error} if error else
                           {"functions": entry["functions"]})
            return
        if self.path == "/planet/skip":
            key = str(data.get("site", ""))
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                if key not in planet.SITE_ORDER + planet.HALLOWEEN_ORDER + planet.VOYAGE_ORDER + planet.SCHOOL_ORDER + planet.LESSON_ORDER or not can_skip(p, key):
                    self._send(200, {"error": "This site can't be skipped yet."})
                    return
                entry = planet_entry(p)
                if key in planet.SITE_ORDER:
                    entry["unlocked"] = max(entry["unlocked"], planet.SITE_ORDER.index(key) + 1)
                if key not in entry.setdefault("skipped", []):
                    entry["skipped"].append(key)   # for the teacher's page
                save_state()
                self._send(200, planet_state(p))
            return
        if self.path == "/planet/hint":
            with lock:
                p = players.get(data.get("id"))
                zone = next((z for z in planet.road() + planet.PRACTICE_ZONES + planet.LESSONS + planet.BUILD_ZONES + planet.HALLOWEEN_ZONES
                             + planet.VOYAGE_ZONES if z["key"] == data.get("zone")), None)
                if not p:
                    self._send(200, {"error": "join"})
                    return
                if not zone:
                    self._send(200, {"error": "No such zone."})
                    return
                entry = planet_entry(p)
                opened = entry["hints"].get(zone["key"], 0)
                entry["hints"][zone["key"]] = min(opened + 1, len(zone["hints"]))
                save_state()
                self._send(200, planet_state(p))
            return
        if self.path == "/cycles/battle":
            if str(data.get("key", "")) != ADMIN_KEY:
                self._send(200, {"error": "Wrong admin key."})
                return
            out = cycles_battle()   # takes the lock itself, only when it must
            with lock:
                body = json.dumps(out).encode()
                save_state()
            self._send(200, body)
            return
        if self.path.startswith("/cake/"):
            self.cake_post(self.path, data)
            return
        if self.path == "/pixel/ej":       # 👑 only from this computer, never from a kid's
            if not self._this_computer():
                self._send(403, {"error": "Only on the teacher's computer."})
                return
            with lock:
                p = players.get(data.get("id"))
                self._send(200, pixel_ej_powers(p) if p else {"error": "join"})
            return
        if self.path.startswith("/pixel/"):
            self._send(200, pixel_post(self.path, data))
            return
        if self.path == "/typing":
            with lock:
                p = players.get(data.get("id"))
                if p:
                    p["code"] = code_in(data)[:2000]
                self._send(200, {"ok": True})
            return
        if self.path == "/next":
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                if not cleared(p):
                    self._send(200, {"error": "Solve this maze first!"})
                elif p["maze"] + 1 < len(mazes_of(p)):
                    p["maze"] += 1
                    reset_to_start(p)
                    save_state()
                    self._send(200, {"ok": True, "maze_index": p["maze"]})
                elif p["world"] + 1 < len(WORLDS):
                    # Finished a world — roll straight into the next one.
                    p["world"] += 1
                    p["maze"] = 0
                    reset_to_start(p)
                    save_state()
                    self._send(200, {"ok": True, "maze_index": 0,
                                     "world_index": p["world"]})
                else:
                    self._send(200, {"ok": True, "done": True})
            return
        if self.path == "/goto":
            # Go back to any solved maze to golf it shorter, or forward only as
            # far as you've unlocked by beating the level in front of it.
            with lock:
                p = players.get(data.get("id"))
                if not p:
                    self._send(200, {"error": "join"})
                    return
                idx = data.get("maze")
                wi = data.get("world", p["world"])
                if not (isinstance(wi, int) and 0 <= wi < len(WORLDS)):
                    self._send(200, {"error": "No such world."})
                elif not (isinstance(idx, int)
                          and 0 <= idx < len(WORLDS[wi]["mazes"])):
                    self._send(200, {"error": "No such maze."})
                elif idx > unlocked_frontier(p, wi):
                    self._send(200, {"error": "🔒 Solve the earlier levels "
                                     "first to unlock this one."})
                else:
                    p["world"], p["maze"] = wi, idx
                    reset_to_start(p)
                    save_state()
                    self._send(200, {"ok": True, "maze_index": idx,
                                     "world_index": wi})
            return
        if self.path == "/admin":
            if str(data.get("key", "")) != ADMIN_KEY:
                self._send(200, {"error": "Wrong admin key."})
                return
            with lock:
                msg = admin_action(data)
                save_state()
                self._send(200, {"ok": msg})
            return
        self._send(404, {"error": "not found"})


    # ---- Cake Shop -------------------------------------------------------------
    # Replies are built under the lock but sent after it, and code is baked
    # without the lock, so a slow program never holds up the rest of the class.

    def cake_get(self, path, query):
        pid = query.get("id", [""])[0]
        with lock:
            p = players.get(pid)
            if path == "/cake/overview":
                body = dict(cake_overview(), address=f"http://{get_lan_ip()}:{PORT}/cake",
                            palette=cake_palette())
            elif path == "/cake/window":
                body = cake_window(p, teacher=query.get("key", [""])[0] == ADMIN_KEY)
            elif path == "/cake/peek":
                # The teacher looks at a student's code for the level they're on.
                if query.get("key", [""])[0] != ADMIN_KEY:
                    body = {"error": "Wrong admin key."}
                elif not p:
                    body = {"error": "No such student."}
                else:
                    entry = cake_entry(p)
                    key = cake.LEVEL_ORDER[cake_frontier(p)]
                    body = {"name": p["name"], "level": key,
                            "level_name": cake.LEVEL_BY_KEY[key]["name"],
                            "code": entry["code"].get(key, ""), "last_error": entry["last_error"],
                            "studio": entry["studio"]}
            elif not p:
                body = {"you": None}
            elif path == "/cake/state":
                body = dict(cake_state(p), palette=cake_palette())
            elif path == "/cake/level":
                key = query.get("level", [""])[0]
                body = cake_level(p, key) if cake_open(p, key) else \
                    {"error": "🔒 Make the customers before this one happy to open it."}
            else:
                body = {"error": "not found"}
            body = json.dumps(body).encode()
        self._send(200, body)

    def cake_post(self, path, data):
        if path == "/cake/teacher":
            with lock:
                body = cake_teacher(data) if str(data.get("key", "")) == ADMIN_KEY \
                    else {"error": "Wrong admin key."}
                save_state()
                self._send(200, body)
            return
        with lock:
            p = players.get(data.get("id"))
            if not p:
                self._send(200, {"error": "join"})
                return
            entry = cake_entry(p)
            unlocked = cake_unlocked(entry)
            if path == "/cake/run":
                key = str(data.get("level", ""))
                if not cake_open(p, key):
                    self._send(200, {"error": "🔒 That level isn't open yet."})
                    return
        code = code_in(data)[:cake.MAX_CODE + 1]
        if path == "/cake/run":
            # Bake without the lock: other students keep working.
            lv = cake.LEVEL_BY_KEY[key]
            results = cake.run_level(lv, code, unlocked, seed=random.randrange(10 ** 9)
                                     if lv.get("bake_off") else 0)
            with lock:
                rewards = cake_record(p, key, code[:cake.MAX_CODE], results)
                save_state()
                body = json.dumps({"runs": results, "rewards": rewards,
                                   "state": cake_state(p)}).encode()
            self._send(200, body)
            return
        if path in ("/cake/studio", "/cake/window"):
            try:
                seed = int(data.get("seed", 0)) % 10 ** 9
            except (TypeError, ValueError):
                seed = 0
            if path == "/cake/studio" and data.get("new_seed"):
                seed = random.randrange(10 ** 9)
            out = cake.studio_bake(code, unlocked, seed=seed)
            with lock:
                entry["studio"] = code[:cake.MAX_CODE]
                if path == "/cake/window":
                    title = str(data.get("title", "")).strip()[:CAKE_TITLE_MAX]
                    if out["error"] or not out["cake"][0]["layers"]:
                        body = {"error": "Bake a cake without errors first, then put it "
                                         "in the window."}
                    elif not title:
                        body = {"error": "Give your cake a name first."}
                    else:
                        old = entry["window"] or {}
                        entry["window"] = {"title": title, "code": code[:cake.MAX_CODE],
                                           "seed": seed, "cake": out["cake"],
                                           "at": int(time.time()),
                                           "hearts": old.get("hearts", []) if
                                           old.get("title") == title else [],
                                           "hidden": False}
                        cake_feed_add(f"🪟 {p['name']} put {title} in the shop window")
                        earned = []
                        if "window" not in entry["badges"]:
                            entry["badges"].append("window")
                            icon, name, how = CAKE_BADGES["window"]
                            earned.append({"icon": icon, "name": name, "how": how})
                        body = {"ok": True, "badges": earned, "state": cake_state(p)}
                else:
                    body = dict(out, seed=seed)
                save_state()
                body = json.dumps(body).encode()
            self._send(200, body)
            return
        with lock:
            if path == "/cake/heart":
                owner = cake_owner(str(data.get("owner", "")))
                w = owner and cake_entry(owner)["window"]
                if not w or owner is p:
                    body = {"error": "You can't heart that cake."}
                else:
                    earned = []
                    if p["id"] in w["hearts"]:
                        w["hearts"].remove(p["id"])
                    else:
                        w["hearts"].append(p["id"])
                        if len(w["hearts"]) == 5:
                            o = cake_entry(owner)
                            if "loved" not in o["badges"]:
                                o["badges"].append("loved")
                                cake_feed_add(f"💖 {owner['name']}'s {w['title']} got 5 hearts")
                        given = sum(p["id"] in (cake_entry(q)["window"] or {}).get("hearts", [])
                                    for q in players.values() if q.get("cake"))
                        if given >= 5 and "kind" not in entry["badges"]:
                            entry["badges"].append("kind")
                            icon, name, how = CAKE_BADGES["kind"]
                            earned.append({"icon": icon, "name": name, "how": how})
                    body = {"hearts": len(w["hearts"]), "hearted": p["id"] in w["hearts"],
                            "badges": earned}
            elif path == "/cake/hint":
                key = str(data.get("level", ""))
                if not cake_open(p, key):
                    body = {"error": "No such level."}
                else:
                    opened = entry["hints"].get(key, 0)
                    entry["hints"][key] = min(opened + 1, len(cake.LEVEL_BY_KEY[key]["hints"]))
                    body = {"hints": cake.LEVEL_BY_KEY[key]["hints"][:entry["hints"][key]]}
            elif path == "/cake/shop":
                name = " ".join(str(data.get("name", "")).split())[:SHOP_NAME_MAX]
                entry["shop"] = name
                body = cake_state(p)
            elif path == "/cake/look":
                opened = unlocked | {("stand", "plate"), ("wallpaper", "strawberry")}
                for slot, kind in (("stand", "stand"), ("wallpaper", "wallpaper")):
                    choice = str(data.get(slot, entry["look"][slot]))
                    if (kind, choice) in opened:
                        entry["look"][slot] = choice
                body = {"look": entry["look"]}
            elif path == "/cake/code":
                key = str(data.get("level", ""))
                if key == "studio":
                    entry["studio"] = code[:cake.MAX_CODE]
                elif cake_open(p, key):
                    entry["code"][key] = code[:cake.MAX_CODE]
                body = {"ok": True}
            else:
                body = {"error": "not found"}
            save_state()
            body = json.dumps(body).encode()
        self._send(200, body)


class ClassroomServer(ThreadingHTTPServer):
    # Python waits for only 5 connections by default; a whole class pressing
    # Run at once overflowed that, so some got "connection reset".
    request_queue_size = 128


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def main():
    back_up_state()
    warning = save_warning()
    load_state()  # bring back the leaderboard and everyone's progress
    ip = get_lan_ip()
    server = ClassroomServer(("0.0.0.0", PORT), Handler)
    banner = "\n".join([
        "=" * 52,
        "  PYTHON QUEST is running!",
        "=" * 52,
        f"  Python Quest: http://{ip}:{PORT}                 (students start here)",
        f"  On laptop:    http://localhost:{PORT}",
        "",
        f"  Bot Rally:    http://{ip}:{PORT}/arena          (one program, 5 trials)",
        f"  Light Cycles: http://{ip}:{PORT}/cycles         (battle royale bots)",
        f"  Cycles show:  http://localhost:{PORT}/cycles/show   (project the battles)",
        f"  Strange Planet: http://{ip}:{PORT}/planet       (hidden-rule rover zones)",
        f"  Planet class: http://localhost:{PORT}/planet/teacher (who's stuck)",
        f"  Planet show:  http://localhost:{PORT}/planet/show    (project the class star meter)",
        f"  Cake Shop:    http://{ip}:{PORT}/cake           (bake cakes for customers)",
        f"  Cake class:   http://localhost:{PORT}/cake/teacher  (who's stuck, the shop window)",
        f"  Cake show:    http://localhost:{PORT}/cake/show     (project the shop window)",
        f"  Pixel Pals:   http://{ip}:{PORT}/pixel          (draw a pal, then code it)",
        f"  Pixel class:  http://localhost:{PORT}/pixel/teacher (who's stuck, the Hang out)",
        f"  Pixel show:   http://localhost:{PORT}/pixel/show    (project the Hang out)",
        f"  Maze library: http://{ip}:{PORT}/classic        (optional practice)",
        f"  Big screen:   http://localhost:{PORT}/screen        (project this)",
        f"  Leaderboard:  http://localhost:{PORT}/leaderboard",
        f"  Admin panel:  http://localhost:{PORT}/admin",
        "  Admin key:    (hidden)",
        "=" * 52,
        f"  New students start in: {WORLDS[DEFAULT_WORLD]['name']} "
        f"({len(WORLDS[DEFAULT_WORLD]['mazes'])} levels)",
        "=" * 52,
        "  Students must be on the same Wi-Fi. Ctrl+C to stop.",
    ])
    print(banner, flush=True)
    if warning:
        print(warning, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        with lock:
            save_state()   # farm days since the last save
        print("\nStopped. Thanks for playing!")


if __name__ == "__main__":
    main()
