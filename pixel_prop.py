"""Prop Hunt: hiders draw a little disguise and stand still as it, among look-alikes.

The look-alikes come from the class's own past disguises (plus a few starters), so a
hand-drawn prop doesn't stand out just for being hand-drawn. Everything here is plain
data and small rules; the round itself lives with the other games in server.py.
"""
import random

import pixel

SIZE = 16
DRAW_SECONDS = 45          # drawing and hiding; ends early once everyone is ready
SEEK_SECONDS = 90
RESULTS_SECONDS = 12
MIN_SQUARES = 6            # fewer than this and you get a look-alike instead
CHECK_PAUSE = 2            # seconds a wrong guess costs the seeker
CHECK_REACH = 32           # how close the seeker must walk, like hide & seek's cover
SQUEAK_GAP = 8             # seconds between one hider's squeaks
SQUEAK_PAID = 3            # squeaks that pay a coin, each round
POOL_MAX = 40              # disguises the class keeps for look-alikes
DECOYS_MIN, DECOYS_EACH, DECOYS_MAX = 8, 3, 14
HEAT = ((40, "HOT!"), (90, "Warm"), (180, "Cold"))     # distance to the nearest hider
SQUEAK_DOES = ("say", "sound", "jump", "spin", "shake", "hearts", "stars", "confetti", "wait")
SQUEAK_PLAIN = [{"do": "shake", "ms": pixel.THING_MS["shake"]}]

INK = "#2a2230"
WHITE = "#ffffff"

# Outlines to start from, for each place. "k" is the outline, and "a", "b", "c" are the
# parts a child colours in. The colourways are how the starter look-alikes are painted.
IDEAS = {
    "park": [
        {"key": "mushroom", "name": "mushroom", "rows": [
            "................",
            "................",
            "................",
            ".....kkkkkk.....",
            "...kkaabaaakk...",
            "..kaaabbaaaaak..",
            ".kaabaaaaaabaak.",
            ".kaaaaaaabbaaak.",
            "kaabbaaaaaaaaaak",
            "kkkkkkkkkkkkkkkk",
            ".....kcccck.....",
            ".....kcccck.....",
            ".....kcccck.....",
            ".....kcccck.....",
            "....kcccccck....",
            "....kkkkkkkk....",
         ], "colours": [{"a": "#e8294f", "b": "#ffffff", "c": "#f1e3c8"},
                        {"a": "#c68642", "b": "#f1c27d", "c": "#f1e3c8"},
                        {"a": "#7a3fe4", "b": "#c5a3ff", "c": "#f1e3c8"}]},
        {"key": "rock", "name": "rock", "rows": [
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            "......kkkk......",
            "....kkaaaakk....",
            "...kaaabaaaak...",
            "..kaaaaaaabaak..",
            "..kabaaaaaaaak..",
            ".kaaaaaabaaaaak.",
            ".kaaabaaaaaacak.",
            "kaaaaaaaacaaaaak",
            "kkkkkkkkkkkkkkkk",
         ], "colours": [{"a": "#9a96a8", "b": "#d3d0dc", "c": "#2fa84f"},
                        {"a": "#55506a", "b": "#9a96a8", "c": "#8ee06b"},
                        {"a": "#c68642", "b": "#ffc266", "c": "#2fa84f"}]},
        {"key": "bush", "name": "bush", "rows": [
            "................",
            "................",
            "................",
            "................",
            "......kkkk......",
            "....kkaabakk....",
            "...kaabaaaaak...",
            "..kaaaaabaaaak..",
            "..kabaaaaaabak..",
            ".kaaaabaaaaaaak.",
            ".kaabaaaaabaaak.",
            "kaaaaaaabaaaabak",
            "kabaaaaaaaaaaaak",
            "kaaaabaaaabaaaak",
            ".kaaaaaaaaaaaak.",
            "..kkkkkkkkkkkk..",
         ], "colours": [{"a": "#2fa84f", "b": "#e8294f"},
                        {"a": "#14633a", "b": "#8ee06b"},
                        {"a": "#2fa84f", "b": "#ffd93b"}]},
        {"key": "stump", "name": "tree stump", "rows": [
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            "...kkkkkkkkkk...",
            "..kbbbbbbbbbbk..",
            "..kkbbbcbbbbkk..",
            "..kakkkkkkkkak..",
            "..kaacaaaacaak..",
            "..kaacaaacaaak..",
            "..kacaaaaacaak..",
            ".kkaacaaaacaakk.",
            "kkkkkkkkkkkkkkkk",
         ], "colours": [{"a": "#8d5524", "b": "#f1c27d", "c": "#4a2c1d"},
                        {"a": "#c68642", "b": "#ffe2c8", "c": "#8d5524"}]},
    ],
    "wedding": [
        {"key": "gift", "name": "gift", "rows": [
            "................",
            "................",
            "................",
            "................",
            "......k..k......",
            ".....kbkkbk.....",
            "......kbbk......",
            "..kkkkkkkkkkkk..",
            "..kaaaabbaaaak..",
            "..kkkkkkkkkkkk..",
            "...kaaabbaaak...",
            "...kaaabbaaak...",
            "...kaaabbaaak...",
            "...kaaabbaaak...",
            "...kaaabbaaak...",
            "...kkkkkkkkkk...",
         ], "colours": [{"a": "#ff8fc7", "b": "#ffffff"},
                        {"a": "#7ab8ff", "b": "#ffd93b"},
                        {"a": "#ffffff", "b": "#e8294f"}]},
        {"key": "cake", "name": "cake", "rows": [
            "................",
            ".......kk.......",
            ".......kck......",
            "......kkkk......",
            ".....kaaaak.....",
            ".....kbbbbk.....",
            "....kkkkkkkk....",
            "....kaaaaaak....",
            "....kbbbbbbk....",
            "...kkkkkkkkkk...",
            "...kaaaaaaaak...",
            "...kaaaaaaaak...",
            "...kbbbbbbbbk...",
            "..kkkkkkkkkkkk..",
            "..kcccccccccck..",
            "..kkkkkkkkkkkk..",
         ], "colours": [{"a": "#ffffff", "b": "#ffc9e3", "c": "#d3d0dc"},
                        {"a": "#fff2a6", "b": "#ff8fc7", "c": "#d3d0dc"}]},
        {"key": "pot", "name": "flower pot", "rows": [
            "................",
            "................",
            "....kkk..kkk....",
            "...kbbbkkbbbk...",
            "...kbcbbbbcbk...",
            "....kbbbbbbk....",
            ".....kkbbkk.....",
            "......kddk......",
            "......kddk......",
            "...kkkkkkkkkk...",
            "...kaaaaaaaak...",
            "....kaaaaaak....",
            "....kaaaaaak....",
            "....kaaaaaak....",
            ".....kaaaak.....",
            ".....kkkkkk.....",
         ], "colours": [{"a": "#c68642", "b": "#ff8fc7", "c": "#ffd93b", "d": "#2fa84f"},
                        {"a": "#ffffff", "b": "#e8294f", "c": "#ffffff", "d": "#2fa84f"},
                        {"a": "#7ab8ff", "b": "#c5a3ff", "c": "#fff2a6", "d": "#14633a"}]},
        {"key": "lantern", "name": "lantern", "rows": [
            "................",
            ".......kk.......",
            "......k..k......",
            ".....kkkkkk.....",
            "....kaaaaaak....",
            "....kabbbbak....",
            "....kabccbak....",
            "....kabccbak....",
            "....kabbbbak....",
            "....kaaaaaak....",
            ".....kkkkkk.....",
            ".......kk.......",
            ".......kk.......",
            ".......kk.......",
            "......kkkk......",
            ".....kkkkkk.....",
         ], "colours": [{"a": "#d9a21b", "b": "#fff2a6", "c": "#ffffff"},
                        {"a": "#55506a", "b": "#ffc266", "c": "#fff2a6"}]},
    ],
}
PLACES = tuple(IDEAS)


def place_of(x):
    """Prop Hunt is played in the Park (left) and the Wedding garden (right)."""
    return "park" if x < pixel.PLACE_W else "wedding"


def _paint(rows, colours):
    palette, letters = [], {}
    for ch in sorted({c for row in rows for c in row} - {"."}):
        hex_ = INK if ch == "k" else colours.get(ch, WHITE)
        if hex_ not in palette:
            palette.append(hex_)
        letters[ch] = pixel.LETTERS[palette.index(hex_)]
    frame = "".join(letters.get(c, ".") for row in rows for c in row)
    return {"size": SIZE, "palette": palette, "frames": [frame], "marks": ""}


def outline(idea):
    """An idea as a colouring-book page: the outline in ink, the rest white."""
    return _paint(idea["rows"], {})


def starters():
    """Painted look-alikes from the outlines, for before the class has played."""
    return [{"pal": _paint(idea["rows"], colours), "place": place, "name": idea["name"]}
            for place, ideas in IDEAS.items() for idea in ideas for colours in idea["colours"]]


def squares(pal):
    return sum(1 for c in pal["frames"][0] if c != ".")


def clean(raw):
    """A disguise from a browser, or None: one 16 by 16 frame and its colours."""
    if not isinstance(raw, dict):
        return None
    palette, frame = raw.get("palette"), raw.get("frame")
    if not isinstance(palette, list) or not 1 <= len(palette) <= pixel.MAX_COLOURS:
        return None
    if not all(isinstance(c, str) and pixel._COLOUR.match(c) for c in palette):
        return None
    if not isinstance(frame, str) or len(frame) != SIZE * SIZE or set(frame) - set(pixel.LETTERS[:len(palette)]) - {"."}:
        return None
    return {"size": SIZE, "palette": list(palette), "frames": [frame], "marks": ""}


def decoy_count(hiders):
    return max(DECOYS_MIN, min(DECOYS_MAX, DECOYS_EACH * hiders))


def look_alike(pool, x, rng=random, used=None):
    """One look-alike that's right for the place at x: often one the class drew.
    `used` counts picks so far, so no drawing turns up more than twice in a round."""
    place = place_of(x)
    kids = [p for p in pool if p["place"] == place and (used is None or used.get(id(p), 0) < 2)]
    pick = rng.choice(kids if kids and rng.random() < .6 else [s for s in starters() if s["place"] == place])
    if used is not None:
        used[id(pick)] = used.get(id(pick), 0) + 1
    return pick


def pick_decoys(pool, count, rng=random, width=2 * pixel.PLACE_W):
    """Look-alikes spread across the play area, each one right for the place it stands in.
    Half of them, when there are enough, are the class's own drawings."""
    out, used = [], {}
    for i in range(count):
        x = round(20 + (i + rng.uniform(.1, .9)) * (width - 40) / count)
        pick = look_alike(pool, x, rng, used)
        out.append({"x": x, "y": round(rng.uniform(.05, .95), 2), "pal": pick["pal"], "name": pick.get("name") or ""})
    return out


def pool_add(pool, pal, x):
    """Keeps a disguise for later rounds' look-alikes, oldest going first."""
    if squares(pal) < MIN_SQUARES:
        return
    pool.append({"pal": pal, "place": place_of(x), "name": ""})
    del pool[:-POOL_MAX]


def heat(distance):
    return next((word for far, word in HEAT if distance < far), "Freezing")


def squeak_steps(code, pal, words_allowed):
    """What a hider's own Squeak program makes their prop do, for everyone to see."""
    if not isinstance(code, str) or not code.strip():
        return SQUEAK_PLAIN
    drawing = dict(pal, key="prop", title="", speed=6, names=[""])
    out = pixel.perform(code, drawing, (), 0, pixel.THING_COMMANDS)
    if out["error"]:
        return SQUEAK_PLAIN
    steps, _ = pixel.thing_steps(out["steps"], 1, words_allowed)
    steps = [s for s in steps if s["do"] in SQUEAK_DOES][:12]
    return steps or SQUEAK_PLAIN
