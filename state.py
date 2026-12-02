import json
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


@dataclass
class Track:
    id: str
    size: int
    mtime_ns: int
    imported: bool


@dataclass
class State:
    playlists: dict = field(default_factory=dict)  # nome -> id playlist
    tracks: dict = field(default_factory=dict)  # percorso -> Track


def load(path: Path) -> State:
    if not path.exists():
        return State()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return State(
            dict(data["playlists"]),
            {p: Track(**t) for p, t in data["tracks"].items()},
        )
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise ValueError(f"Registro danneggiato: {path} ({error})") from error


def save(state: State, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(state), ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
