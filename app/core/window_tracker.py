from __future__ import annotations

import threading
import time

from app.core.capture_context import foreground_context


class WindowTracker:
    """Keep a short in-memory history of non-capture foreground windows."""
    def __init__(self):
        self.lock = threading.Lock()
        self.latest = None
        self.running = True
        self.thread = threading.Thread(target=self._sample, name="ScreenshotNamerWindowTracker", daemon=True)
        self.thread.start()

    def _sample(self):
        while self.running:
            context = foreground_context()
            if context.app or context.title:
                with self.lock:
                    self.latest = (time.monotonic(), context)
            time.sleep(0.15)

    def recent(self, max_age: float = 8.0):
        with self.lock:
            sample = self.latest
        if sample and time.monotonic() - sample[0] <= max_age:
            return sample[1]
        return foreground_context()

    def stop(self):
        self.running = False
        self.thread.join(timeout=2)
