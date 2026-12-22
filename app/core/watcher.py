from __future__ import annotations

import queue
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from app.core.processor import Job, process
from app.core.window_tracker import WindowTracker
from app.naming.namer import eligible


class FolderHandler(FileSystemEventHandler):
    def __init__(self, owner):
        self.owner = owner

    def on_created(self, event):
        if not event.is_directory:
            self.owner.enqueue(Path(event.src_path))

    def on_moved(self, event):
        if not event.is_directory:
            self.owner.cancel_path(Path(event.src_path))
            self.owner.enqueue(Path(event.dest_path))

    def on_deleted(self, event):
        if not event.is_directory:
            self.owner.cancel_path(Path(event.src_path))


class FolderWatcher:
    def __init__(self, folder: Path, status):
        self.folder = folder
        self.status = status
        self.tracker = WindowTracker()
        self.jobs: dict[str, Job] = {}
        self.lock = threading.Lock()
        self.work = queue.Queue()
        self.observer = Observer()
        self.observer.schedule(FolderHandler(self), str(folder), recursive=False)
        self.observer.start()
        self.worker = threading.Thread(target=self._work, name="ScreenshotNamerWorker", daemon=True)
        self.worker.start()

    def enqueue(self, path: Path):
        if not eligible(path):
            return
        key = str(path).casefold()
        with self.lock:
            if key in self.jobs:
                return
            job = Job(path, self.tracker.recent())
            self.jobs[key] = job
        self.work.put(job)
        self.status("Processing screenshot")

    def cancel_path(self, path: Path):
        with self.lock:
            job = self.jobs.get(str(path).casefold())
            if job:
                job.cancelled = True

    def _work(self):
        while True:
            job = self.work.get()
            if job is None:
                self.work.task_done()
                return
            try:
                result = process(job, self.ocr, self.status)
            except Exception as exc:
                self.status(f"Processing error: {exc}")
                result = "processing error"
            with self.lock:
                self.jobs.pop(str(job.path).casefold(), None)
            self.status("Watching" if result not in {"cancelled", "no window context"} else "Watching")
            self.work.task_done()

    @property
    def ocr(self):
        if not hasattr(self, "_ocr"):
            from app.ocr.engine import LocalOCR
            self._ocr = LocalOCR()
        return self._ocr

    def stop(self):
        self.tracker.stop()
        with self.lock:
            for job in self.jobs.values():
                job.cancelled = True
        self.observer.stop()
        self.observer.join(timeout=5)
        self.work.put(None)
        self.worker.join(timeout=10)
