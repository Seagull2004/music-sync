import subprocess

def run(script: str):
    subprocess.run(["osascript", "-e", script], check=True)


def confirm():
    ans = input("⚠️ This will DELETE ALL Apple Music library content. Type YES to continue: ")
    return ans == "YES"


def reset_playlists():
    script = '''
    tell application "Music"
        repeat with p in (get user playlists)
            try
                delete p
            end try
        end repeat
    end tell
    '''
    run(script)


def reset_tracks():
    script = '''
    tell application "Music"
        try
            delete every track of library playlist 1
        end try
    end tell
    '''
    run(script)


if __name__ == "__main__":
    if not confirm():
        print("Aborted.")
        exit()

    print("Deleting playlists...")
    reset_playlists()

    print("Deleting tracks...")
    reset_tracks()

    print("Done.")
