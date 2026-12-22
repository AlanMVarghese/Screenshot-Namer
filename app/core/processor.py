from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from app.core.capture_context import Context
from app.naming.keywords import useful_text
from app.naming.namer import build_stem, eligible, rename_no_overwrite


@dataclass
class Job:
    path: Path
    context: Context
    identity: tuple[int, int, int, int] | None = None
    cancelled: bool = False


def file_identity(path: Path) -> tuple[int, int, int, int]:
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def process(job: Job, ocr, status) -> str:
    path = job.path
    deadline = time.monotonic() + 20
    previous = None
    stable = 0
    while time.monotonic() < deadline:
        if job.cancelled or not path.exists():
            return "cancelled"
        try:
            stat = path.stat()
        except OSError:
            return "cancelled"
        current = (stat.st_size, stat.st_mtime_ns)
        stable = stable + 1 if current == previous else 0
        previous = current
        if stable >= 2:
            break
        time.sleep(0.35)
    else:
        return "unstable"
    try:
        if job.identity is None:
            job.identity = file_identity(path)
        elif file_identity(path) != job.identity:
            return "cancelled"
    except OSError:
        return "cancelled"
    if not eligible(path):
        return "cancelled"
    try:
        text = useful_text(ocr.read(path))
    except Exception as exc:
        status(f"OCR error: {exc}")
        return "OCR error"
    try:
        if job.cancelled or not path.exists() or file_identity(path) != job.identity or not eligible(path):
            return "cancelled"
    except OSError:
        return "cancelled"
    try:
        from datetime import datetime
        modified = path.stat().st_mtime
        stem = build_stem(job.context.app, job.context.title, text, datetime.fromtimestamp(modified))
        if not stem:
            return "no window context"
        try:
            if job.cancelled or not path.exists() or file_identity(path) != job.identity or not eligible(path):
                return "cancelled"
        except OSError:
            return "cancelled"
        return str(rename_no_overwrite(path, stem))
    except OSError as exc:
        status(f"Rename error: {exc}")
        return "rename error"
