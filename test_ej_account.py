"""👑 ej's own test account: only from this computer, and every level in every game is open."""
import json
import os
import tempfile
import threading
import unittest
from unittest import mock
from urllib.request import Request, urlopen

import cake
import pixel
import planet
import server


class EjAccountTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.saved = dict(server.players), server.STATE_FILE, server.next_player_num[0]
        server.players.clear()
        server.STATE_FILE = os.path.join(self.folder.name, "scores.json")
        self.httpd = server.ClassroomServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        server.players.clear()
        server.players.update(self.saved[0])
        server.STATE_FILE, server.next_player_num[0] = self.saved[1], self.saved[2]
        self.folder.cleanup()

    def get(self, path):
        with urlopen(self.base + path) as response:
            return json.loads(response.read())

    def post(self, path, data):
        request = Request(self.base + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
        with urlopen(request) as response:
            return json.loads(response.read())

    def elsewhere(self):
        """Requests as if from a student's computer."""
        return mock.patch.object(server.Handler, "_this_computer", return_value=False)

    def test_ej_joins_from_this_computer_with_everything_open(self):
        pid = self.post("/join", {"name": "EJ"})["id"]
        p = server.players[pid]
        last_world = len(server.WORLDS) - 1
        self.assertEqual(server.unlocked_frontier(p, last_world), len(server.WORLDS[last_world]["mazes"]) - 1)
        self.assertTrue(all(server.rally_unlocked(p, i) for i in range(len(server.RALLY_LEAGUES))))
        for key in planet.SITE_ORDER + planet.PRACTICE_ORDER + planet.HALLOWEEN_ORDER + planet.BUILD_ORDER:
            self.assertTrue(server.planet_open(p, key), key)
        state = server.planet_state(p)
        shown = {s["key"]: s["open"] for z in state["zones"] for s in z["sites"]}
        for key in planet.SITE_ORDER + planet.PRACTICE_ORDER + planet.HALLOWEEN_ORDER:
            self.assertTrue(shown.get(key), key)
        self.assertTrue(server.cake_open(p, cake.LEVEL_ORDER[-1]))
        entry = server.pixel_entry(p)
        self.assertTrue(server.pixel_is_open(entry, pixel.LEVEL_ORDER[-1]))
        self.assertTrue(server.arcade_open(entry))

    def test_a_student_is_not_given_everything(self):
        p = server.players[self.post("/join", {"name": "Ada"})["id"]]
        self.assertFalse(server.planet_open(p, planet.SITE_ORDER[-1]))
        self.assertFalse(server.cake_open(p, cake.LEVEL_ORDER[-1]))

    def test_nobody_else_can_join_as_ej(self):
        with self.elsewhere():
            self.assertIn("error", self.post("/join", {"name": "ej"}))
            self.assertIn("id", self.post("/join", {"name": "Ada"}))

    def test_ej_id_from_another_computer_counts_as_not_joined(self):
        pid = self.post("/join", {"name": "ej"})["id"]
        self.assertNotEqual(self.post("/run", {"id": pid, "code": "move()"}).get("error"), "join")
        with self.elsewhere():
            self.assertEqual(self.post("/run", {"id": pid, "code": "move()"}).get("error"), "join")
            self.assertNotEqual((self.get(f"/planet/state?id={pid}").get("you") or {}).get("name"), "ej")


if __name__ == "__main__":
    unittest.main()
