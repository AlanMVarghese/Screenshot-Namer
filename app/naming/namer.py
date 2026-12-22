from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path

SEPARATOR = " - "
MAX_STEM_LENGTH = 150
DEFAULT_NAME = re.compile(r"^(?:Screenshot \(\d+\)|Screenshot \d{4}-\d{2}-\d{2} \d{6})\.png$", re.I)


def eligible(path: Path) -> bool:
    return path.suffix.lower() == ".png" and bool(DEFAULT_NAME.fullmatch(path.name))


def sanitize_part(value: str) -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", value)
    value = re.sub(r"\s+", " ", value).strip().rstrip(".")
    if any(character.isalnum() for character in value):
        value = "".join(character if character.isalnum() or character.isspace() else " " for character in value)
    value = re.sub(r"\s+", " ", value).strip().rstrip(".")
    return value


def deduplicate_words(parts: list[str]) -> list[str]:
    """Keep each case-insensitive word once, favoring earlier name components."""
    seen: set[str] = set()
    cleaned = []
    for part in parts:
        def keep(match: re.Match[str]) -> str:
            word = match.group(0)
            key = word.casefold()
            if key in seen:
                return ""
            seen.add(key)
            return word

        part = re.sub(r"\w+", keep, part, flags=re.UNICODE)
        part = re.sub(r"\s+", " ", part).strip(" -_.")
        part = re.sub(r"\s+([,;:!?])", r"\1", part)
        cleaned.append(part)
    return cleaned


def build_stem(app: str, title: str, ocr: str, when: datetime) -> str | None:
    parts = deduplicate_words([sanitize_part(p) for p in (app, title, ocr)])
    parts = [p for p in parts if p]
    if not parts:
        return None
    parts.append(when.strftime("%Y-%m-%d %H-%M-%S"))
    stem = SEPARATOR.join(parts)
    return stem[:MAX_STEM_LENGTH].rstrip(" .-")


def rename_no_overwrite(source: Path, stem: str) -> Path:
    """Hard-link then unlink gives atomic create-if-absent behavior on one volume."""
    candidate_stem = stem
    for n in range(10000):
        if n:
            suffix = f" ({n})"
            candidate_stem = stem[:MAX_STEM_LENGTH-len(suffix)].rstrip(" .-") + suffix
        destination = source.with_name(candidate_stem + ".png")
        try:
            # Windows hard links fail if destination exists; source and destination share a directory.
            os.link(source, destination)
        except FileExistsError:
            continue
        try:
            source.unlink()
        except OSError:
            destination.unlink(missing_ok=True)
            raise
        return destination
    raise FileExistsError("Unable to find an unused screenshot name")
