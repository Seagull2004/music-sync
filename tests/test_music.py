import subprocess, unittest
from music import Music


class MusicTest(unittest.TestCase):
    def fake(self, stdout="", code=0):
        self.calls = []

        def run(cmd, **kw):
            self.calls.append(cmd)
            return subprocess.CompletedProcess(cmd, code, stdout, "boom")

        return Music(run)

    def test_values_are_passed_as_argv(self):
        name = 'L\'estate "2026"'
        self.assertEqual(self.fake("PID\n").create_playlist(name), "PID")
        cmd = self.calls[0]
        self.assertEqual((cmd[0], cmd[-1]), ("osascript", name))
        self.assertNotIn(name, cmd[2])

    def test_snapshot_parsing(self):
        out = "L\x1fT1\x1fT2\x1e" "P\x1fP1\x1fRock, \"live\"\x1fT1\x1e" "P\x1fP2\x1fVuota\x1e\n"
        snap = self.fake(out).snapshot()
        self.assertEqual(snap.library, {"T1", "T2"})
        self.assertEqual(snap.playlists, {"P1": ('Rock, "live"', {"T1"}), "P2": ("Vuota", set())})

    def test_failure_raises(self):
        with self.assertRaises(RuntimeError):
            self.fake(code=1).delete_track("T1")
