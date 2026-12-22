from __future__ import annotations

import threading
from pathlib import Path

from app.config.settings import load, save
from app.core.watcher import FolderWatcher
from app.ui.settings_dialog import configure
from app.ui.tray import Tray


class Application:
    def __init__(self):
        self.settings = load()
        self.watcher = None
        self.tray = Tray(self.settings, self.open_settings, self.toggle, self.exit)
        self.lock = threading.RLock()

    def set_status(self, text):
        self.tray.set_status(text)

    def restart_watcher(self):
        with self.lock:
            if self.watcher:
                self.watcher.stop()
                self.watcher = None
            folder = Path(self.settings.folder) if self.settings.folder else None
            if not self.settings.enabled:
                self.set_status("Disabled")
            elif not folder or not folder.is_dir():
                self.set_status("Folder unavailable")
            else:
                self.watcher = FolderWatcher(folder, self.set_status)
                self.set_status("Watching")

    def open_settings(self):
        if not configure(self.settings):
            return
        self.restart_watcher()

    def toggle(self):
        self.settings.enabled = not self.settings.enabled
        save(self.settings)
        self.restart_watcher()

    def exit(self):
        if self.watcher:
            self.watcher.stop()
            self.watcher = None
        self.tray.stop()

    def run(self):
        if not self.settings.configured or not self.settings.folder:
            if not configure(self.settings, initial=True):
                return
        self.restart_watcher()
        self.tray.run()


def main():
    Application().run()


if __name__ == "__main__":
    main()
