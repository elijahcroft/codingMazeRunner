"""🗺 Twin maps on the look() and if levels (Look-Out Point, Fork Road): a run
drives the student's map and a longer (or mirrored) twin, and needs both."""
import json
import os
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen

import planet
import server

WAYS = {(-1, 0): "north", (1, 0): "south", (0, 1): "east", (0, -1): "west"}
TWIN_SITES = [s for z in (planet.LOOKOUT, planet.FORK_ROAD) for s in z["sites"]]


def counted(s, v):
    """The route a student counts off their map: one drive per square."""
    zi, zone, _ = planet.find_site(s["key"])
    frames = planet.drive(s["reference"], v, zone["rules"], zi)["frames"]
    moves = (WAYS.get((b["r"] - a["r"], b["c"] - a["c"])) for a, b in zip(frames, frames[1:]))
    return "".join(f"{m}()\n" for m in moves if m)


class TwinEngineTests(unittest.TestCase):
    def test_the_answer_wins_every_map_and_every_twin(self):
        for s in TWIN_SITES:
            zi, zone, _ = planet.find_site(s["key"])
            for v in s["variants"] + s.get("twin_extra", []):
                self.assertTrue(planet.drive(s["reference"], v, zone["rules"], zi)["reached"], s["key"])

    def test_a_counted_route_never_wins_its_twin(self):
        # (A longer route also wins a shorter map, so the twin is always longer.)
        for s in TWIN_SITES:
            zi, zone, _ = planet.find_site(s["key"])
            for own, v in enumerate(s["variants"]):
                code = counted(s, v)
                self.assertTrue(planet.drive(code, v, zone["rules"], zi)["reached"])
                twin = planet.twin_variant(s, own)
                self.assertFalse(planet.drive(code, twin, zone["rules"], zi)["reached"], (s["key"], own))

    def test_trying_one_way_then_the_other_falls_in_the_crater(self):
        # With rock the wrong way, north(2) then south(2) won both maps without an if.
        for key, a, b in (("p47", "north(2)", "south(2)"), ("p48", "east(3)", "west(3)")):
            s = planet.find_site(key)[2]
            zi, zone, _ = planet.find_site(key)
            for code in (f"{a}\n{b}\n", f"{b}\n{a}\n"):
                ends = [planet.drive(code, v, zone["rules"], zi)["end"] for v in s["variants"]]
                self.assertIn("fell", ends, (key, code))

    def test_teach_to_look_has_a_loop_for_each_way_driven_only_by_loop(self):
        self.assertEqual(planet.twin_loops(planet.find_site("p39")[2]),
                         {"east": 'while look("east") != "rock":\n    east()'})
        self.assertEqual(set(planet.twin_loops(planet.find_site("p44")[2])), {"east", "west"})
        self.assertEqual(planet.twin_loops(planet.find_site("p45")[2]), {})   # east both ways
        self.assertEqual(planet.twin_loops(planet.find_site("p47")[2]), {})   # an if level

    def test_teach_to_check_is_the_if_and_else_on_the_first_fork_levels(self):
        self.assertEqual(planet.twin_check(planet.find_site("p47")[2]), planet.find_site("p47")[2]["reference"])
        self.assertIsNone(planet.twin_check(planet.find_site("p49")[2]))   # a loop with an if in it
        self.assertIsNone(planet.twin_check(planet.find_site("p39")[2]))

    def test_only_these_two_zones_have_twins(self):
        keys = {s["key"] for z in planet.ZONES + planet.PRACTICE_ZONES for s in z["sites"] if s.get("twin")}
        self.assertEqual(keys, {s["key"] for s in TWIN_SITES})


class TwinServerTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.saved = dict(server.players), server.STATE_FILE, dict(server.planet_class_settings)
        server.players.clear()
        server.planet_runs.clear()
        server.planet_class_settings.update(easy=True)
        server.STATE_FILE = os.path.join(self.folder.name, "scores.json")
        self.httpd = server.ClassroomServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        server.players.clear()
        server.players.update(self.saved[0])
        server.STATE_FILE = self.saved[1]
        server.planet_class_settings.clear()
        server.planet_class_settings.update(self.saved[2])
        server.planet_runs.clear()
        self.folder.cleanup()

    def post(self, path, data):
        request = Request(self.base + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
        with urlopen(request) as response:
            return json.loads(response.read())

    def get(self, path):
        with urlopen(self.base + path) as response:
            return json.loads(response.read())

    def test_a_counted_route_wins_one_map_and_the_level_stays_open(self):
        pid = self.post("/join", {"name": "Ada"})["id"]
        s = planet.find_site("p39")[2]
        own = planet.variant_index(pid, s)
        out = self.post("/planet/run", {"id": pid, "site": "p39", "code": counted(s, s["variants"][own])})
        self.assertEqual([r["which"] for r in out["runs"]], ["twin", "yours"])
        self.assertFalse(out["runs"][0]["reached"])
        self.assertTrue(out["runs"][1]["reached"])
        self.assertIn("twin map", out["runs"][0]["explain"]["what"])
        self.assertIn("while look", out["runs"][0]["explain"]["next"])
        self.assertNotIn("p39", server.players[pid]["planet"]["solved"])
        # The class screens replay the map that missed.
        self.assertEqual(server.planet_runs[-1]["map"], out["runs"][0]["map"])

    def test_the_answer_wins_and_the_page_gets_the_twin_map(self):
        pid = self.post("/join", {"name": "Ada"})["id"]
        view = self.get(f"/planet/site?id={pid}&site=p47")
        self.assertNotEqual(view["twin"]["map"], view["map"])
        out = self.post("/planet/run", {"id": pid, "site": "p47", "code": planet.find_site("p47")[2]["reference"]})
        self.assertEqual([r["which"] for r in out["runs"]], ["yours", "twin"])
        self.assertTrue(all(r["reached"] for r in out["runs"]))
        self.assertIn("p47", server.players[pid]["planet"]["solved"])

    def test_the_teacher_sees_the_ideas_a_student_has_won_with(self):
        pid = self.post("/join", {"name": "Ada"})["id"]
        self.post("/planet/run", {"id": pid, "site": "p39", "code": planet.find_site("p39")[2]["reference"]})
        row = next(r for r in server.planet_class()["students"] if r["id"] == pid)
        self.assertEqual(row["ideas"], ["while"])

    def test_a_level_cleared_by_counting_before_twins_is_marked_to_try_again(self):
        pid = self.post("/join", {"name": "Ada"})["id"]
        entry = server.planet_entry(server.players[pid])
        entry["solved"].update(p39=5, p40=4)
        entry["code"].update(p39="east(5)\n", p40='while look("south") != "rock":\n    south()\n')
        sites = {s["key"]: s for z in self.get(f"/planet/state?id={pid}")["zones"] for s in z["sites"]}
        self.assertTrue(sites["p39"]["twin_todo"])
        self.assertFalse(sites["p40"]["twin_todo"])
        self.assertFalse(sites["p41"]["twin_todo"])   # (not cleared yet)
        self.assertFalse(sites["p1"]["twin_todo"])

    def test_a_classmate_who_counted_is_not_named_as_a_helper(self):
        ada, bo, cy = (self.post("/join", {"name": n})["id"] for n in ("Ada", "Bo", "Cy"))
        for pid, code in ((bo, "east(5)\n"), (cy, planet.find_site("p39")[2]["reference"])):
            entry = server.planet_entry(server.players[pid])
            entry["solved"]["p39"] = 5
            entry["code"]["p39"] = code
            entry["active"] = int(__import__("time").time())
        self.assertEqual(server.planet_helpers(server.players[ada], "p39"), ["Cy"])

    def test_other_levels_have_one_map(self):
        pid = self.post("/join", {"name": "Ada"})["id"]
        self.assertNotIn("twin", self.get(f"/planet/site?id={pid}&site=p1"))
        self.assertEqual(len(self.post("/planet/run", {"id": pid, "site": "p1", "code": "east(3)\n"})["runs"]), 1)


if __name__ == "__main__":
    unittest.main()
