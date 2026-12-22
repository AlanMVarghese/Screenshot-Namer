from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / "ScreenshotNamer"
SETTINGS_FILE = APP_DIR / "settings.json"


@dataclass
class Settings:
    folder: str = ""
    enabled: bool = True
    launch_at_login: bool = True
    configured: bool = False


def load() -> Settings:
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        return Settings(**{k: v for k, v in data.items() if k in Settings.__annotations__})
    except (OSError, ValueError, TypeError):
        return Settings()


def save(settings: Settings) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")


def apply_startup(enabled: bool) -> None:
    """Create/remove the per-user Run entry without requiring administrator rights."""
    if os.name != "nt":
        return
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
        if enabled:
            import sys
            if getattr(sys, "frozen", False):
                command = f'"{sys.executable}"'
            else:
                command = f'"{sys.executable}" "{Path(__file__).resolve().parents[2] / "main.py"}"'
            winreg.SetValueEx(key, "ScreenshotNamer", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "ScreenshotNamer")
            except FileNotFoundError:
                pass
