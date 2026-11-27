"""Dữ liệu giả: ô chữ nhật, chi phí đường thẳng. Để A và D làm song song với B, C."""

import math
import random

from ccpp.cost import path_time, segment_time
from ccpp.types import Cell, GTSPInstance, Point, SweepPattern


def _zigzag(x0: float, y0: float, x1: float, y1: float, spacing: float) -> list[Point]:
    """Zig-zag với đường quét nằm ngang, bắt đầu ở góc dưới trái."""
    lanes = max(1, math.ceil((y1 - y0) / spacing))
    step = (y1 - y0) / lanes
    path: list[Point] = []
    for k in range(lanes):
        y = y0 + (k + 0.5) * step
        ends = (x0, x1) if k % 2 == 0 else (x1, x0)
        path.extend((x, y) for x in ends)
    return path


def _patterns(cell: Cell, spacing: float) -> list[SweepPattern]:
    """8 phương án: 2 hướng quét x lật gương x đi ngược."""
    (x0, y0), _, (x1, y1), _ = cell.boundary
    horizontal = _zigzag(x0, y0, x1, y1, spacing)
    vertical = [(x, y) for y, x in _zigzag(y0, x0, y1, x1, spacing)]
    result = []
    for angle, base, mirror in (
        (0.0, horizontal, lambda p: (x0 + x1 - p[0], p[1])),
        (math.pi / 2, vertical, lambda p: (p[0], y0 + y1 - p[1])),
    ):
        for path in (base, [mirror(p) for p in base]):
            for ordered in (path, path[::-1]):
                result.append(SweepPattern(cell.id, tuple(ordered), angle, path_time(ordered)))
    return result


def fake_instance(n_cells: int, seed: int = 0, spacing: float = 3.0) -> tuple[list[Cell], GTSPInstance]:
    """n_cells ô chữ nhật không chồng nhau trên lưới; cùng seed cho cùng kết quả."""
    rng = random.Random(seed)
    columns = math.ceil(math.sqrt(n_cells))
    cells = []
    for i in range(n_cells):
        row, column = divmod(i, columns)
        x0, y0 = column * 50.0 + rng.uniform(0, 10), row * 50.0 + rng.uniform(0, 10)
        x1, y1 = x0 + rng.uniform(10, 35), y0 + rng.uniform(10, 35)
        cells.append(Cell(i, ((x0, y0), (x1, y0), (x1, y1), (x0, y1))))

    patterns = [p for cell in cells for p in _patterns(cell, spacing)]
    transfer = tuple(
        tuple(
            math.inf if a.cell_id == b.cell_id else segment_time(math.dist(a.exit, b.entry))
            for b in patterns
        )
        for a in patterns
    )
    return cells, GTSPInstance(tuple(patterns), transfer)
