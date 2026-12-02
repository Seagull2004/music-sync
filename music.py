"""Adattatore AppleScript per Music. I valori passano sempre da argv."""
import subprocess

from planner import Snapshot

SNAPSHOT = '''
on run argv
    set fs to character id 31
    set rs to character id 30
    set AppleScript's text item delimiters to fs
    tell application "Music"
        set ids to {}
        if (count of tracks of library playlist 1) > 0 then set ids to persistent ID of every track of library playlist 1
        set out to "L" & fs & (ids as text) & rs
        repeat with p in (get every user playlist)
            if (smart of p is false) and (special kind of p is none) then
                set ids to {}
                if (count of tracks of p) > 0 then set ids to persistent ID of every track of p
                set out to out & "P" & fs & (persistent ID of p) & fs & (name of p)
                if (count of ids) > 0 then set out to out & fs & (ids as text)
                set out to out & rs
            end if
        end repeat
    end tell
    return out
end run
'''


def _script(body: str, prelude: str = "") -> str:
    return f'on run argv\n{prelude}\ntell application "Music"\n{body}\nend tell\nend run'


CREATE = _script("return persistent ID of (make new user playlist with properties {name:item 1 of argv})")
DELETE_PLAYLIST = _script("delete (every user playlist whose persistent ID is (item 1 of argv))")
IMPORT = _script(
    "set t to add theFile to library playlist 1\nreturn persistent ID of t",
    "set theFile to POSIX file (item 1 of argv)",
)
ADD = _script(
    "set t to first track of library playlist 1 whose persistent ID is (item 1 of argv)\n"
    "duplicate t to (first user playlist whose persistent ID is (item 2 of argv))"
)
REMOVE = _script(
    "set p to first user playlist whose persistent ID is (item 2 of argv)\n"
    "delete (every track of p whose persistent ID is (item 1 of argv))"
)
DELETE_TRACK = _script("delete (every track of library playlist 1 whose persistent ID is (item 1 of argv))")


class Music:
    def __init__(self, run=subprocess.run):
        self._runner = run

    def _run(self, script: str, *args: str) -> str:
        result = self._runner(
            ["osascript", "-e", script, *args], capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Music: {result.stderr.strip()}")
        return result.stdout.removesuffix("\n")

    def snapshot(self) -> Snapshot:
        snap = Snapshot({}, set())
        for record in self._run(SNAPSHOT).split("\x1e"):
            kind, *fields = record.split("\x1f")
            if kind == "L":
                snap.library = set(filter(None, fields))
            elif kind == "P":
                pid, name, *tracks = fields
                snap.playlists[pid] = (name, set(tracks))
        return snap

    def create_playlist(self, name: str) -> str:
        return self._run(CREATE, name)

    def delete_playlist(self, pid: str):
        self._run(DELETE_PLAYLIST, pid)

    def import_file(self, path: str) -> str:
        return self._run(IMPORT, path)

    def add(self, track_id: str, pid: str):
        self._run(ADD, track_id, pid)

    def remove(self, track_id: str, pid: str):
        self._run(REMOVE, track_id, pid)

    def delete_track(self, track_id: str):
        self._run(DELETE_TRACK, track_id)
