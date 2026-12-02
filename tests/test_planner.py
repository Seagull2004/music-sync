import tempfile, unittest, unicodedata
from pathlib import Path
from scanner import Scan, FileInfo
from state import State, Track, load, save
from planner import Action, Snapshot, make_plan

I = FileInfo(1, 10)
A, B = "/m/Rock/a.mp3", "/m/Chill/a.mp3"


def synced(imported=True):
    state = State({"Rock": "P1"}, {A: Track("T1", 1, 10, imported)})
    snap = Snapshot({"P1": ("Rock", {"T1"})}, {"T1"})
    return state, snap


def kinds(actions):
    return [a.kind for a in actions]


class PlannerTest(unittest.TestCase):
    def plan(self, playlists, state, snap, **kw):
        return make_plan(Scan(playlists, **kw), state, snap)

    def test_new_folder(self):
        acts, warns = self.plan({"Rock": {A: I}}, State(), Snapshot({}, set()))
        self.assertEqual(kinds(acts), ["create_playlist", "import"])
        self.assertEqual(warns, [])

    def test_unchanged(self):
        self.assertEqual(self.plan({"Rock": {A: I}}, *synced())[0], [])

    def test_deleted_imported_file(self):
        acts = self.plan({"Rock": {}}, *synced())[0]
        self.assertEqual(kinds(acts), ["delete_track", "remove"])

    def test_deleted_preexisting_file(self):
        self.assertEqual(kinds(self.plan({"Rock": {}}, *synced(False))[0]), ["remove"])

    def test_track_in_unmanaged_playlist_is_kept_in_library(self):
        state, snap = synced()
        snap.playlists["U"] = ("Mia", {"T1"})
        self.assertEqual(kinds(self.plan({"Rock": {}}, state, snap)[0]), ["remove"])

    def test_moved(self):
        acts = self.plan({"Rock": {}, "Chill": {B: I}}, *synced())[0]
        self.assertEqual(kinds(acts), ["create_playlist", "move", "add", "remove"])
        self.assertEqual((acts[1].old_path, acts[1].path, acts[1].track_id), (A, B, "T1"))

    def test_replaced(self):
        acts = self.plan({"Rock": {A: FileInfo(2, 20)}}, *synced())[0]
        self.assertEqual(kinds(acts), ["delete_track", "import"])
        acts = self.plan({"Rock": {A: FileInfo(2, 20)}}, *synced(False))[0]
        self.assertEqual(kinds(acts), ["import", "remove"])

    def test_deleted_folder(self):
        acts = self.plan({"Altro": {}}, *synced())[0]
        self.assertEqual(kinds(acts), ["delete_track", "create_playlist", "delete_playlist"])

    def test_renamed_folder(self):
        acts = self.plan({"Chill": {B: I}}, *synced())[0]
        self.assertEqual(kinds(acts), ["create_playlist", "move", "add", "delete_playlist"])

    def test_unmanaged_homonym_is_skipped(self):
        acts, warns = self.plan({"Rock": {A: I}}, State(), Snapshot({"U": ("Rock", set())}, set()))
        self.assertEqual(acts, [])
        self.assertEqual(len(warns), 1)

    def test_manual_addition_removed_not_deleted(self):
        state, snap = synced()
        snap.playlists["P1"][1].add("X")
        snap.library.add("X")
        acts = self.plan({"Rock": {A: I}}, state, snap)[0]
        self.assertEqual([(a.kind, a.track_id) for a in acts], [("remove", "X")])

    def test_vanished_playlist_and_track_are_recreated(self):
        state, _ = synced()
        acts = self.plan({"Rock": {A: I}}, state, Snapshot({}, set()))[0]
        self.assertEqual(kinds(acts), ["create_playlist", "import"])

    def test_offline_file_untouched(self):
        self.assertEqual(self.plan({"Rock": {}}, *synced(), offline={A})[0], [])
        _, warns = self.plan({"Rock": {}}, *synced(), offline={A})
        self.assertEqual(len(warns), 1)

    def test_unicode_forms_match(self):
        nfd = lambda s: unicodedata.normalize("NFD", s)
        path = "/m/Città/a.mp3"
        state = State({nfd("Città"): "P1"}, {nfd(path): Track("T1", 1, 10, True)})
        snap = Snapshot({"P1": (nfd("Città"), {"T1"})}, {"T1"})
        self.assertEqual(self.plan({"Città": {path: I}}, state, snap)[0], [])


class StateTest(unittest.TestCase):
    def test_roundtrip_missing_and_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "state.json"
            self.assertEqual(load(path), State())
            save(synced()[0], path)
            self.assertEqual(load(path), synced()[0])
            path.write_text("{")
            with self.assertRaises(ValueError):
                load(path)
