from __future__ import annotations

from pathlib import Path
from typing import TypeAlias

OCRLine: TypeAlias = tuple[str, float, float, float]


class LocalOCR:
    def __init__(self) -> None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as exc:
            raise RuntimeError("RapidOCR is not installed. Reinstall Screenshot Namer.") from exc
        self.engine = RapidOCR()

    def read(self, path: Path) -> list[OCRLine]:
        result, _ = self.engine(str(path))
        if not result:
            return []
        from PIL import Image
        lines = []
        with Image.open(path) as image:
            gray = image.convert("L")
            width, height = gray.size
            for row in result:
                if len(row) < 3:
                    continue
                text = str(row[1])
                points = row[0]
                xs = [float(point[0]) for point in points]
                ys = [float(point[1]) for point in points]
                left, right = max(0, int(min(xs))), min(width, int(max(xs)) + 1)
                top, bottom = max(0, int(min(ys))), min(height, int(max(ys)) + 1)
                line_height = max(0, bottom - top)
                crop = gray.crop((left, top, right, bottom))
                pixels = list(crop.getdata())
                ink_density = sum(pixel < 150 for pixel in pixels) / max(1, len(pixels))
                lines.append((text, line_height, float(row[2]), ink_density))
        return lines
