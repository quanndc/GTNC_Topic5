"""Số đo chất lượng đường đi, theo định nghĩa trong report/sections/problem.tex. Phụ trách: D.

Vùng được quét là path ⊕ B, với B là hình tròn bán kính spacing / 2.
"""

import math
from dataclasses import dataclass

import shapely

from ccpp.cost import path_length, path_time
from ccpp.types import Point, Polygon

TURN_EPS = 1e-6  # rad; đổi hướng nhỏ hơn mức này coi là đi thẳng


@dataclass(frozen=True)
class Metrics:
    coverage: float  # tỉ lệ diện tích được phủ, 0..1
    overlap: float  # diện tích bị quét lặp / diện tích đa giác
    length: float  # m
    turns: int
    flight_time: float  # s
    compute_time: float  # s


def count_turns(path: list[Point]) -> int:
    """Số đỉnh mà tại đó hướng đi thay đổi (quay đầu 180° cũng tính). Bỏ qua điểm trùng."""
    points = [p for i, p in enumerate(path) if i == 0 or p != path[i - 1]]
    turns = 0
    for a, b, c in zip(points, points[1:], points[2:]):
        u = (b[0] - a[0], b[1] - a[1])
        v = (c[0] - b[0], c[1] - b[1])
        angle = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
        turns += abs(angle) > TURN_EPS
    return turns


def evaluate(polygon: Polygon, path: list[Point], spacing: float, compute_time: float) -> Metrics:
    """path là toàn bộ đường bay (quét trong ô + đường nối), spacing là bề rộng vệt quét."""
    region = shapely.Polygon(polygon.outer, polygon.holes)
    area = region.area
    radius = spacing / 2
    segments = [shapely.LineString([a, b]) for a, b in zip(path, path[1:]) if a != b]

    if segments:
        swept = region.intersection(shapely.union_all([s.buffer(radius) for s in segments])).area
        # Tổng từng đoạn trừ hợp: tính cả phần chồng ở hai đầu các đoạn liên tiếp (xem báo cáo).
        overlap = sum(region.intersection(s.buffer(radius)).area for s in segments) - swept
    elif path:
        swept, overlap = region.intersection(shapely.Point(path[0]).buffer(radius)).area, 0.0
    else:
        swept, overlap = 0.0, 0.0

    return Metrics(
        coverage=swept / area,
        overlap=overlap / area,
        length=path_length(path),
        turns=count_turns(path),
        flight_time=path_time(path),
        compute_time=compute_time,
    )
