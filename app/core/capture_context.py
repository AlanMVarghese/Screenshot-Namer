from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class Context:
    app: str = ""
    title: str = ""


def foreground_context() -> Context:
    if __import__("os").name != "nt":
        return Context()
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return Context()
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(min(length + 1, 2048))
    user32.GetWindowTextW(hwnd, buf, len(buf))
    title = buf.value.strip()
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        import psutil
        proc = psutil.Process(pid.value)
        app = proc.name().removesuffix(".exe")
        if app.casefold() in {"snippingtool", "screenshotnamer", "explorer"}:
            return Context()
        known = {"chrome": "Chrome", "msedge": "Microsoft Edge", "firefox": "Firefox", "code": "Visual Studio Code", "winword": "Microsoft Word", "excel": "Microsoft Excel", "powerpnt": "Microsoft PowerPoint", "notepad": "Notepad"}
        app = known.get(app.casefold(), re.sub(r"[-_.]+", " ", app).strip().title())
    except Exception:
        app = ""
    return Context(app, title)

