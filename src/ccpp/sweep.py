"""Phụ trách: C."""

import math

from ccpp.cost import path_time
from ccpp.types import Cell, Point, Polygon, Ring, SweepPattern

EPS = 1e-12


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _hull(points: list[Point]) -> list[Point]:
    """Bao lồi ngược chiều kim đồng hồ (monotone chain), bỏ điểm thẳng hàng."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts
    lower: list[Point] = []
    for p in pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list[Point] = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def min_width(points: list[Point]) -> tuple[float, float]:
    """Rotating calipers: trả về (bề rộng nhỏ nhất, góc cạnh tạo ra bề rộng đó).

    Đường quét song song với cạnh này thì số lượt quét = bề rộng / spacing là ít nhất.
    """
    hull = _hull(points)
    n = len(hull)
    if n < 3:
        raise ValueError("cần bao lồi có ít nhất 3 đỉnh")
    best_width, best_angle = math.inf, 0.0
    j = 1
    for i in range(n):
        a, b = hull[i], hull[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        length = math.hypot(ex, ey)
        if length < EPS:
            continue
        # con trỏ đối diện chỉ tiến về phía trước, nên toàn bộ vòng lặp là O(n)
        while _cross(a, b, hull[(j + 1) % n]) > _cross(a, b, hull[j]) + EPS:
            j = (j + 1) % n
        width = abs(_cross(a, b, hull[j])) / length
        if width < best_width:
            best_width, best_angle = width, math.atan2(ey, ex)
    return best_width, best_angle


def _lanes(ring: Ring, angle: float, spacing: float) -> list[tuple[float, float, float]]:
    """Các lượt quét song song với `angle`, cách nhau ~spacing: (s_lo, t, s_hi)."""
    u = (math.cos(angle), math.sin(angle))
    v = (-math.sin(angle), math.cos(angle))
    pts = [(x * u[0] + y * u[1], x * v[0] + y * v[1]) for x, y in ring]  # (s, t)
    t_lo = min(t for _, t in pts)
    t_hi = max(t for _, t in pts)
    count = max(1, math.ceil((t_hi - t_lo) / spacing))
    step = (t_hi - t_lo) / count
    lanes = []
    for k in range(count):
        t = t_lo + (k + 0.5) * step
        xs = [
            s0 + (t - t0) * (s1 - s0) / (t1 - t0)
            for (s0, t0), (s1, t1) in zip(pts, pts[1:] + pts[:1])
            if t0 != t1 and (t0 - t) * (t1 - t) <= 0
        ]
        if xs and max(xs) - min(xs) > EPS:
            lanes.append((min(xs), t, max(xs)))
    return lanes


def sweep_patterns(cells: list[Cell], spacing: float) -> list[SweepPattern]:
    """Các phương án zig-zag của mọi ô; spacing là bề rộng vệt quét.

    Mỗi ô cho 4 phương án: 2 hướng (cạnh bề rộng nhỏ nhất và vuông góc với nó)
    x 2 chiều đi. Chỉ đúng với ô lồi (ô của phân rã boustrophedon).
    """
    if spacing <= 0:
        raise ValueError("spacing phải dương")
    patterns = []
    for cell in cells:
        _, base = min_width(list(cell.boundary))
        for angle in (base, base + math.pi / 2):
            u = (math.cos(angle), math.sin(angle))
            v = (-math.sin(angle), math.cos(angle))
            waypoints: list[Point] = []
            for k, (lo, t, hi) in enumerate(_lanes(cell.boundary, angle, spacing)):
                ends = ((lo, t), (hi, t)) if k % 2 == 0 else ((hi, t), (lo, t))
                waypoints += [(s * u[0] + t_ * v[0], s * u[1] + t_ * v[1]) for s, t_ in ends]
            if len(waypoints) < 2:
                continue
            for path in (tuple(waypoints), tuple(reversed(waypoints))):
                patterns.append(SweepPattern(cell.id, path, angle, path_time(path)))
    return patterns


def cost_matrix(polygon: Polygon, patterns: list[SweepPattern]) -> list[list[float]]:
    """Chi phí đường ngắn nhất tránh lỗ (visibility graph), xem GTSPInstance.transfer."""
    raise NotImplementedError("C: visibility graph")
