from os import getenv
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from dotenv import load_dotenv
from sync import sync

class Handler(FileSystemEventHandler):

    def on_any_event(self, event):
        print(event)
        sync(ROOT)


load_dotenv()
ROOT = getenv("ROOT")

if ROOT == None:
    print("ROOT variable not found")
    exit()

observer = Observer()
observer.schedule(
    Handler(),
    ROOT,
    recursive=True,
)

observer.start()

try:
    observer.join()
except KeyboardInterrupt:
    observer.stop()
