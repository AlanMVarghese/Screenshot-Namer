"""Select a few visually prominent OCR lines with deterministic heuristics."""
import re

BOILERPLATE = {"file", "edit", "view", "help", "home", "search", "settings", "close", "save", "cancel", "ok", "menu", "sign in", "back", "next", "more"}
URL_OR_EMAIL = re.compile(
    r"(?:https?://|www\.)\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|"
    r"\b(?:[A-Za-z0-9-]+\.)+(?:com|net|org|edu|gov|io|co|app|dev|ai|info|biz)\b\S*",
    re.I,
)
NUMBER_ONLY = re.compile(r"^[\d\s.,:%$€£¥()+/#-]+$")


def useful_text(raw) -> str:
    """Keep up to two large/high-contrast lines; prefer words to numeric strings."""
    if isinstance(raw, str):
        lines = [(line, 1.0, 1.0, 0.0) for line in raw.splitlines()]
    else:
        lines = raw

    candidates = []
    numeric = []
    seen = set()
    for text, height, confidence, density in lines:
        text = URL_OR_EMAIL.sub(" ", str(text))
        text = re.sub(r"\s+", " ", text).strip(" |•·\t")
        if len(text) < 3 or text.casefold() in BOILERPLATE or confidence < 0.25:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        candidate = (text, height, confidence, density)
        if NUMBER_ONLY.fullmatch(text):
            numeric.append(candidate)
        elif len(set(re.sub(r"\W", "", text.casefold()))) >= 3:
            candidates.append(candidate)

    selected = candidates if candidates else numeric
    selected.sort(key=lambda item: (item[1], item[3], item[2]), reverse=True)
    phrases = [item[0][:60] for item in selected[:2]]
    return " ".join(phrases)
