from planner import Snapshot


class FakeMusic:
    def __init__(self):
        self.playlists, self.library, self.files, self.broken, self.n = {}, set(), {}, set(), 0

    def _id(self):
        self.n += 1
        return f"ID{self.n}"

    def snapshot(self):
        return Snapshot({k: (n, set(t)) for k, (n, t) in self.playlists.items()}, set(self.library))

    def create_playlist(self, name):
        pid = self._id()
        self.playlists[pid] = (name, set())
        return pid

    def delete_playlist(self, pid):
        del self.playlists[pid]

    def import_file(self, path):
        if path in self.broken:
            raise RuntimeError("rotto")
        if self.files.get(path) not in self.library:
            self.files[path] = self._id()
            self.library.add(self.files[path])
        return self.files[path]

    def add(self, tid, pid):
        self.playlists[pid][1].add(tid)

    def remove(self, tid, pid):
        self.playlists[pid][1].discard(tid)

    def delete_track(self, tid):
        self.library.discard(tid)
        for _, tracks in self.playlists.values():
            tracks.discard(tid)
