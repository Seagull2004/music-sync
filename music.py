import subprocess


def run_applescript(script: str):
    subprocess.run(
        ["osascript", "-e", script],
        check=True,
    )

def create_playlist(name: str):
    script = f'''
    tell application "Music"
        if not (exists playlist "{name}") then
            make new user playlist with properties {{name:"{name}"}}
        end if
    end tell
    '''
    run_applescript(script)

def delete_playlist(name: str):
    script = f'''
    tell application "Music"
        if exists playlist "{name}" then
            delete playlist "{name}"
        end if
    end tell
    '''
    run_applescript(script)


def add_track_to_playlist(path: str, playlist: str):
    script = f'''
    tell application "Music"
        set theFile to POSIX file "{path}"

        -- ensure track exists in library
        set theTrack to missing value

        try
            set theTrack to first track of library playlist 1 whose location is theFile
        on error
            set theTrack to add theFile
        end try

        -- add to playlist (CORRECT WAY)
        duplicate theTrack to playlist "{playlist}"
    end tell
    '''
    run_applescript(script)
