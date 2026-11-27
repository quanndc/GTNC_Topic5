"""Đọc đa giác từ JSON: {"outer": [[x, y], ...], "holes": [[[x, y], ...], ...]}."""

import json
from pathlib import Path

from ccpp.types import Polygon, Ring


def _ring(points: list) -> Ring:
    return tuple((float(x), float(y)) for x, y in points)


def load_polygon(path: str | Path) -> Polygon:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Polygon(_ring(data["outer"]), tuple(_ring(h) for h in data.get("holes", [])))
