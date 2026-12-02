import tempfile, unittest, unicodedata
from pathlib import Path
from scanner import scan_library, LibraryError


class ScannerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def touch(self, rel):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x")
        return str(p)

    def test_nested_files_belong_to_top_folder(self):
        a = self.touch("Rock/a.mp3")
        b = self.touch("Rock/Live/b.M4A")
        scan = scan_library(str(self.root))
        self.assertEqual(set(scan.playlists["Rock"]), {a, b})
        self.assertEqual(scan.playlists["Rock"][a].size, 1)

    def test_loose_and_flac_are_skipped(self):
        loose = self.touch("loose.mp3")
        flac = self.touch("Rock/c.flac")
        scan = scan_library(str(self.root))
        self.assertEqual(scan.playlists, {"Rock": {}})
        self.assertEqual(sorted(scan.skipped), sorted([loose, flac]))

    def test_hidden_files_ignored(self):
        self.touch("Rock/._a.mp3")
        self.touch(".nascosta/a.mp3")
        self.assertEqual(scan_library(str(self.root)).playlists, {"Rock": {}})

    def test_icloud_placeholder_is_offline(self):
        self.touch("Rock/.a.mp3.icloud")
        scan = scan_library(str(self.root))
        self.assertEqual(scan.offline, {str(self.root / "Rock/a.mp3")})

    def test_missing_or_empty_root_raises(self):
        self.touch("loose.mp3")
        for root in (self.root, self.root / "nope"):
            with self.assertRaises(LibraryError):
                scan_library(str(root))

    def test_empty_folder_is_empty_playlist(self):
        (self.root / unicodedata.normalize("NFD", "Città")).mkdir()
        self.assertEqual(scan_library(str(self.root)).playlists, {"Città": {}})
