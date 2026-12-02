import os
import sys
from pathlib import Path

import state as registry
from planner import make_plan
from scanner import LibraryError, scan_library
from state import Track, nfc

STATE_PATH = Path.home() / "Library/Application Support/music-sync/state.json"
ENV_PATH = Path(__file__).with_name(".env")

LABELS = {
    "create_playlist": "Nuova playlist",
    "import": "Aggiungo",
    "move": "Sposto",
    "add": "Metto in playlist",
    "remove": "Tolgo dalla playlist",
    "delete_track": "Tolgo dalla libreria",
    "delete_playlist": "Elimino la playlist",
}


def read_root(env_path: Path = ENV_PATH):
    if os.environ.get("ROOT"):
        return os.environ["ROOT"]
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == "ROOT":
                return value.strip().strip("\"'") or None
    return None


def describe(action, state):
    known = {t.id: p for p, t in state.tracks.items()}
    path = action.path or known.get(action.track_id, "")
    what = Path(path).name if path else ("un brano aggiunto a mano" if action.track_id else "")
    where = f"«{action.playlist}»" if action.playlist else ""
    return " ".join(part for part in (LABELS[action.kind], what, where) if part)


def apply(actions, scan, state, snap, music, save):
    errors = []
    # chiavi in NFC, così disco, registro e Music parlano degli stessi nomi
    state.playlists = {nfc(n): p for n, p in state.playlists.items()}
    files = {p: i for tracks in scan.playlists.values() for p, i in tracks.items()}

    imported_now = set()  # (playlist, id) appena aggiunti: non vanno ritolti

    def forget(path):
        for key in [k for k in state.tracks if nfc(k) == nfc(path)]:
            del state.tracks[key]

    for action in actions:
        try:
            if action.kind == "create_playlist":
                state.playlists[action.playlist] = music.create_playlist(action.playlist)
            elif action.kind == "import":
                track_id = music.import_file(action.path)
                ours = any(t.id == track_id and t.imported for t in state.tracks.values())
                info = files[action.path]
                forget(action.path)
                state.tracks[action.path] = Track(
                    track_id, info.size, info.mtime_ns, ours or track_id not in snap.library)
                save()  # registrato anche se l'aggiunta alla playlist fallisce
                music.add(track_id, state.playlists[action.playlist])
                imported_now.add((action.playlist, track_id))
            elif action.kind == "move":
                old = next(k for k in state.tracks if nfc(k) == nfc(action.old_path))
                state.tracks[action.path] = state.tracks.pop(old)
            elif action.kind == "add":
                music.add(action.track_id, state.playlists[action.playlist])
            elif action.kind == "remove":
                if (action.playlist, action.track_id) in imported_now:
                    continue
                music.remove(action.track_id, state.playlists[action.playlist])
            elif action.kind == "delete_track":
                music.delete_track(action.track_id)
                forget(action.path)
            elif action.kind == "delete_playlist":
                music.delete_playlist(state.playlists[action.playlist])
                del state.playlists[action.playlist]
            save()
        except Exception as error:  # un file difettoso non ferma gli altri
            errors.append(f"{describe(action, state)}: {error}")

    if not errors:
        # voci senza più un file (brani preesistenti o già spariti da Music)
        alive = {nfc(p) for p in files} | {nfc(p) for p in scan.offline}
        state.tracks = {p: t for p, t in state.tracks.items() if nfc(p) in alive}
        save()
    return errors


def main(root=None, music=None, state_path=STATE_PATH, ask=input, say=print) -> int:
    root = root or read_root()
    if not root:
        say("ROOT non impostata: scrivi ROOT=/percorso/della/musica nel file .env")
        return 1
    if music is None:
        from music import Music
        music = Music()

    try:
        scan = scan_library(root)
        state = registry.load(state_path)
        snap = music.snapshot()
    except (LibraryError, ValueError, RuntimeError, OSError) as error:
        say(str(error))
        return 1

    actions, warnings = make_plan(scan, state, snap)
    for path in scan.skipped:
        say(f"Saltato (FLAC o fuori dalle cartelle): {path}")
    for warning in warnings:
        say(warning)
    if not actions:
        say("Tutto già allineato.")
        return 0

    say("\nCosa cambierà:")
    for action in actions:
        say(f"  {describe(action, state)}")
    if ask("\nProcedo? [s/N] ").strip().lower() != "s":
        say("Annullato, non ho cambiato nulla.")
        return 0

    errors = apply(actions, scan, state, snap, music,
                   lambda: registry.save(state, state_path))
    if errors:
        say("\nNon riuscito:")
        for error in errors:
            say(f"  {error}")
        return 1
    say("Fatto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
