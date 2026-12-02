import os
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

AUDIO_EXTENSIONS = {".mp3", ".m4a", ".aac", ".wav", ".aiff"}
UNSUPPORTED_EXTENSIONS = {".flac"}


class LibraryError(Exception):
    pass


@dataclass(frozen=True)
class FileInfo:
    size: int
    mtime_ns: int


@dataclass
class Scan:
    playlists: dict = field(default_factory=dict)  # nome -> {percorso: FileInfo}
    skipped: list = field(default_factory=list)
    offline: set = field(default_factory=set)


def _fail(error):
    # una cartella illeggibile non deve sembrare una cartella svuotata
    raise LibraryError(f"Impossibile leggere {error.filename}: {error.strerror}")


def scan_library(root: str) -> Scan:
    root_path = Path(root).expanduser()
    if not root_path.is_dir():
        raise LibraryError(f"La cartella della musica non esiste: {root}")
    root_path = root_path.resolve()
    scan = Scan()

    for entry in sorted(root_path.iterdir()):
        if entry.name.startswith("."):
            continue
        if not entry.is_dir():
            if entry.suffix.lower() in AUDIO_EXTENSIONS | UNSUPPORTED_EXTENSIONS:
                scan.skipped.append(str(entry))
            continue

        tracks = scan.playlists.setdefault(unicodedata.normalize("NFC", entry.name), {})
        for folder, dirs, files in os.walk(entry, onerror=_fail):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(files):
                path = Path(folder) / name
                if name.startswith("."):
                    if name.endswith(".icloud"):
                        real = path.with_name(name[1:-len(".icloud")])
                        if real.suffix.lower() in AUDIO_EXTENSIONS:
                            scan.offline.add(str(real))
                elif path.suffix.lower() in UNSUPPORTED_EXTENSIONS:
                    scan.skipped.append(str(path))
                elif path.suffix.lower() in AUDIO_EXTENSIONS and path.is_file():
                    stat = path.stat()
                    tracks[str(path)] = FileInfo(stat.st_size, stat.st_mtime_ns)

    if not scan.playlists:
        raise LibraryError(f"Nessuna cartella in {root}: non sincronizzo nulla.")
    return scan
