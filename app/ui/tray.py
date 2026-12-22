from __future__ import annotations

import threading
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

from app.ui.settings_dialog import configure


def make_icon():
    image = Image.new("RGBA", (64, 64), (36, 92, 160, 255))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((10, 13, 54, 48), radius=5, outline="white", width=3)
    draw.ellipse((26, 23, 39, 36), outline="white", width=3)
    draw.rectangle((22, 52, 42, 55), fill="white")
    return image


class Tray:
    def __init__(self, settings, on_settings, on_toggle, on_exit):
        self.settings = settings
        self.on_settings = on_settings
        self.on_toggle = on_toggle
        self.on_exit = on_exit
        self.status = "Starting"
        self.icon = pystray.Icon("Screenshot Namer", make_icon(), "Screenshot Namer", self._menu())

    def _menu(self):
        return pystray.Menu(
            pystray.MenuItem(lambda item: "Disable automatic renaming" if self.settings.enabled else "Enable automatic renaming", lambda icon, item: self.on_toggle()),
            pystray.MenuItem("Open settings", lambda icon, item: threading.Thread(target=self.on_settings, daemon=True).start()),
            pystray.MenuItem("Select/change folder…", lambda icon, item: threading.Thread(target=self.on_settings, daemon=True).start()),
            pystray.MenuItem(lambda item: f"Status: {self.status}", None, enabled=False),
            pystray.MenuItem("Exit", lambda icon, item: self.on_exit()),
        )

    def set_status(self, text):
        self.status = text
        try:
            self.icon.title = f"Screenshot Namer — {text}"
            self.icon.update_menu()
        except Exception:
            pass

    def run(self):
        self.icon.run()

    def stop(self):
        self.icon.stop()
