"""The real save file holds every student's work. Running the tests must never touch it.

On 2026-11-22 a full test run wrote three made-up students over scores.json."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import server

HERE = os.path.dirname(os.path.abspath(__file__))


class TestsNeverTouchTheRealSaves(unittest.TestCase):
    def fresh(self, code, **env):
        env = {**{k: v for k, v in os.environ.items() if k != "MAZE_STATE_FILE"}, **env}
        return subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def test_importing_the_server_saves_somewhere_else(self):
        # In a fresh Python, so another test's own STATE_FILE can't hide it.
        path = self.fresh("import server; server.save_state(); print(server.STATE_FILE)")
        self.assertNotEqual(os.path.dirname(os.path.abspath(path)), HERE)

    def test_a_save_file_named_by_hand_is_still_used(self):
        self.assertEqual(self.fresh("import server; print(server.STATE_FILE)", MAZE_STATE_FILE="/x/mine.json"),
                         "/x/mine.json")


class AGoodBackupIsNeverLost(unittest.TestCase):
    """Only the newest few startup backups were kept, whatever was in them: five starts on a wiped
    save threw away every good one."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        patch = mock.patch.object(server, "STATE_FILE", os.path.join(self.folder, "scores.json"))
        patch.start()
        self.addCleanup(patch.stop)

    def save(self, players):
        with open(server.STATE_FILE, "w") as f:
            f.write('{"players": {%s}}' % ", ".join(f'"p{i}": {{"name": "Student {i}"}}' for i in range(players)))

    def start(self, n):
        with mock.patch("time.strftime", return_value=f"202611{n:02}-0900"):
            server.back_up_state()

    def backups(self):
        return sorted(f for f in os.listdir(self.folder) if ".start-" in f)

    def test_the_fullest_backup_stays_however_many_starts_come_after(self):
        self.save(68)
        self.start(1)
        self.save(3)
        for n in range(2, 12):
            self.start(n)
        kept = self.backups()
        self.assertEqual(kept[0], "scores.json.start-20261101-0900")
        self.assertEqual(len(kept), server.BACKUPS_KEPT + 1)

    def test_starting_on_a_wiped_save_says_so_and_how_to_get_it_back(self):
        self.save(68)
        self.start(1)
        self.save(3)
        self.start(2)
        warning = server.save_warning()
        self.assertIn("3 students", warning)
        self.assertIn("68", warning)
        self.assertIn(f"cp '{server.STATE_FILE}.start-20261101-0900' '{server.STATE_FILE}'", warning)

    def test_a_save_that_cannot_be_read_says_so(self):
        self.save(68)
        self.start(1)
        with open(server.STATE_FILE, "w") as f:
            f.write('{"players": {"p1"')
        self.start(2)
        self.assertIn("can't be read", server.save_warning())
        self.assertIn(".start-20261101-0900", server.save_warning())

    def test_no_warning_when_all_is_well(self):
        self.assertEqual(server.save_warning(), "")             # a first start, no save yet
        self.save(10)
        self.start(1)
        self.assertEqual(server.save_warning(), "")
        self.save(9)                                            # a student or two removed is fine
        self.start(2)
        self.assertEqual(server.save_warning(), "")


if __name__ == "__main__":
    unittest.main()
