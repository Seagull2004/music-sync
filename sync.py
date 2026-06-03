from os import getenv
from scanner import scan_library
from music import create_playlist, add_track_to_playlist
from dotenv import load_dotenv

def sync(ROOT):
    scan = scan_library(ROOT)

    for playlist in scan:
        create_playlist(playlist)
        for song in scan[playlist]:
            add_track_to_playlist(song, playlist)

if __name__ == "__main__":
    load_dotenv()
    ROOT = getenv("ROOT")

    if ROOT is None:
        print("ROOT non trovata")
        exit()
    sync(ROOT)
