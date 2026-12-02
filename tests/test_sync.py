import tempfile, unittest
from pathlib import Path
from unittest import mock
import state as registry
import sync
from tests.fake_music import FakeMusic


class SyncTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "music"
        (self.root / "Rock").mkdir(parents=True)
        self.a, self.b = self.root / "Rock/a.mp3", self.root / "Rock/b.mp3"
        self.a.write_bytes(b"a")
        self.b.write_bytes(b"bb")
        self.state_path = Path(tmp.name) / "state.json"
        self.music = FakeMusic()

    def run_sync(self, answer="s"):
        out = []
        code = sync.main(str(self.root), self.music, self.state_path,
                         ask=lambda _: answer, say=out.append)
        return code, "\n".join(out)

    def test_preexisting_track_not_marked_imported(self):
        self.music.import_file(str(self.a))
        self.run_sync()
        tracks = registry.load(self.state_path).tracks
        self.assertFalse(tracks[str(self.a)].imported)
        self.assertTrue(tracks[str(self.b)].imported)

    def test_failure_keeps_successes_and_rerun_has_no_duplicates(self):
        self.music.broken.add(str(self.b))
        code, out = self.run_sync()
        self.assertEqual(code, 1)
        self.assertIn("b.mp3", out)
        self.assertEqual(list(registry.load(self.state_path).tracks), [str(self.a)])
        self.music.broken.clear()
        self.assertEqual(self.run_sync()[0], 0)
        self.assertEqual(len(self.music.library), 2)
        self.assertEqual(len(self.music.playlists), 1)
        self.assertIn("Tutto già allineato", self.run_sync()[1])

    def test_answer_no_changes_nothing(self):
        self.run_sync("")
        self.assertEqual((self.music.playlists, self.music.library), ({}, set()))
        self.assertFalse(self.state_path.exists())

    def test_move_and_folder_removal(self):
        self.run_sync()
        (self.root / "Chill").mkdir()
        self.a.rename(self.root / "Chill/a.mp3")
        self.b.unlink()
        (self.root / "Rock").rmdir()
        self.assertEqual(self.run_sync()[0], 0)
        self.assertEqual([(n, len(t)) for n, t in self.music.playlists.values()], [("Chill", 1)])
        self.assertEqual(len(self.music.library), 1)
        self.assertEqual(list(registry.load(self.state_path).tracks), [str(self.root / "Chill/a.mp3")])

    def test_root_from_env_file(self):
        env = self.root.parent / ".env"
        env.write_text('# nota\nROOT="/la mia/musica"\n')
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(sync.read_root(env), "/la mia/musica")

    def test_replaced_preexisting_track_stays_in_playlist(self):
        self.music.import_file(str(self.a))
        self.run_sync()
        self.a.write_bytes(b"nuovo contenuto")
        self.run_sync()
        [(_, tracks)] = self.music.playlists.values()
        self.assertIn(self.music.files[str(self.a)], tracks)
