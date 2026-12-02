from dataclasses import dataclass

from state import nfc

ORDER = ["delete_track", "create_playlist", "import", "move", "add", "remove", "delete_playlist"]


@dataclass
class Snapshot:
    playlists: dict  # id playlist -> (nome, {id tracce})
    library: set


@dataclass
class Action:
    kind: str
    playlist: str = ""
    path: str = ""
    track_id: str = ""
    old_path: str = ""


def make_plan(scan, state, snap):
    actions, warnings = [], []
    registry = {nfc(p): (p, t) for p, t in state.tracks.items()}
    managed = {nfc(n): pid for n, pid in state.playlists.items() if pid in snap.playlists}
    managed_ids = set(managed.values())
    unmanaged = [v for pid, v in snap.playlists.items() if pid not in managed_ids]
    taken = {nfc(name) for name, _ in unmanaged}
    kept_elsewhere = set().union(*(ids for _, ids in unmanaged))

    on_disk = {nfc(p) for tracks in scan.playlists.values() for p in tracks}
    offline = {nfc(p) for p in scan.offline}
    # voci del registro il cui file non c'è più: candidate a spostamento o rimozione
    gone = {k: v for k, v in registry.items() if k not in on_disk and k not in offline}

    wanted = {}  # nome playlist -> id tracce che devono restarci
    used = set()  # id ancora legati a un file: mai togliere dalla libreria
    doomed = {}  # id da togliere dalla libreria -> percorso nel registro
    pending = []  # (nome, percorso) da importare
    replaced = set()  # id sostituiti: spariscono già con delete_track

    for key in offline:
        if key in registry:
            used.add(registry[key][1].id)
        warnings.append(f"Solo su iCloud, lasciato com'è: {key}")

    for name, files in sorted(scan.playlists.items()):
        skipped = name in taken and name not in managed
        if skipped:
            warnings.append(f"Esiste già una playlist «{name}» non creata dal sync: salto la cartella.")
        elif name not in managed:
            actions.append(Action("create_playlist", name))
        keep = wanted.setdefault(name, set())
        current = snap.playlists[managed[name]][1] if name in managed else set()
        keep.update(
            t.id for key, (_, t) in registry.items()
            if key in offline and t.id in current
        )

        for path, info in sorted(files.items()):
            entry = registry.get(nfc(path))
            if entry:
                old_path, track = entry
                same = (track.size, track.mtime_ns) == (info.size, info.mtime_ns)
                if same and track.id in snap.library:
                    used.add(track.id)
                    keep.add(track.id)
                    if not skipped and track.id not in current:
                        actions.append(Action("add", name, path, track.id))
                    continue
                if skipped:
                    used.add(track.id)
                    continue
                if not same and track.imported and track.id in snap.library:
                    doomed[track.id] = old_path
                    replaced.add(track.id)
                pending.append((name, path))
                continue
            if skipped:
                continue

            moved = next(
                (k for k, (p, t) in gone.items()
                 if nfc(p.rsplit("/", 1)[-1]) == nfc(path.rsplit("/", 1)[-1])
                 and (t.size, t.mtime_ns) == (info.size, info.mtime_ns)
                 and t.id in snap.library),
                None,
            )
            if moved is None:
                pending.append((name, path))
                continue
            old_path, track = gone.pop(moved)
            used.add(track.id)
            keep.add(track.id)
            actions.append(Action("move", name, path, track.id, old_path))
            if track.id not in current:
                actions.append(Action("add", name, path, track.id))

    for old_path, track in gone.values():
        if track.imported and track.id in snap.library:
            doomed[track.id] = old_path

    for track_id, path in doomed.items():
        if track_id not in used and track_id not in kept_elsewhere:
            actions.append(Action("delete_track", path=path, track_id=track_id))

    actions += [Action("import", name, path) for name, path in pending]

    for name, pid in managed.items():
        if name not in scan.playlists:
            actions.append(Action("delete_playlist", name))
            continue
        for track_id in sorted(snap.playlists[pid][1] - wanted[name]):
            if track_id in replaced and track_id not in used and track_id not in kept_elsewhere:
                continue
            actions.append(Action("remove", name, track_id=track_id))

    actions.sort(key=lambda a: ORDER.index(a.kind))
    return actions, warnings
