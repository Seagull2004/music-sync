from pathlib import Path

AUDIO_EXTENSIONS = {
    ".mp3",
    ".m4a",
    ".aac",
    ".wav",
    ".aiff",
    ".flac",
}


def scan_library(root: str) -> dict[str, set[str]]:
    result = {}

    root_path = Path(root)

    for playlist_dir in root_path.iterdir():
        if not playlist_dir.is_dir():
            continue

        tracks = set()

        for file in playlist_dir.iterdir():
            if file.suffix.lower() in AUDIO_EXTENSIONS:
                tracks.add(str(file.resolve()))

        result[playlist_dir.name] = tracks

    return result



