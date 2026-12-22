"""Phụ trách: C."""

import math

import shapely

from ccpp.cost import path_length, path_time
from ccpp.types import Cell, Point, Polygon, Ring, SweepPattern

EPS = 1e-12
TOLERANCE = 1e-7  # m; sai số khi kiểm tra đường nằm trong ô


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


def _boundary_path(ring: Ring, start: Point, end: Point) -> list[Point]:
    """Các đỉnh trung gian khi đi từ start đến end dọc biên ô, chọn chiều ngắn hơn."""
    n = len(ring)
    edges = [shapely.LineString([ring[i], ring[(i + 1) % n]]) for i in range(n)]
    i, j = (min(range(n), key=lambda k: edges[k].distance(shapely.Point(p))) for p in (start, end))
    if i == j:
        return []
    forward = [ring[(i + 1 + k) % n] for k in range((j - i) % n)]
    backward = [ring[(i - k) % n] for k in range((i - j) % n)]
    return min(forward, backward, key=lambda via: path_length([start, *via, end]))


def _zigzag(ring: Ring, region, angle: float, spacing: float) -> list[Point] | None:
    """Đường zig-zag nằm trọn trong ô, hoặc None nếu có lượt quét bị ô không lồi cắt đôi."""
    u = (math.cos(angle), math.sin(angle))
    v = (-math.sin(angle), math.cos(angle))
    path: list[Point] = []
    for k, (lo, t, hi) in enumerate(_lanes(ring, angle, spacing)):
        start, end = ((s * u[0] + t * v[0], s * u[1] + t * v[1]) for s in ((lo, hi) if k % 2 == 0 else (hi, lo)))
        if not region.covers(shapely.LineString([start, end])):
            return None
        if path and not region.covers(shapely.LineString([path[-1], start])):
            path += _boundary_path(ring, path[-1], start)  # đoạn nối thẳng ra ngoài ô thì đi men biên
        path += [start, end]
    return path or None


def sweep_patterns(cells: list[Cell], spacing: float) -> list[SweepPattern]:
    """Các phương án zig-zag của mọi ô; spacing là bề rộng vệt quét.

    Hướng thử: cạnh bề rộng nhỏ nhất và vuông góc với nó, mỗi hướng 2 chiều đi. Ô không lồi
    có thể loại cả hai; khi đó dùng đường quét đứng, luôn hợp lệ với ô đơn điệu theo x.
    """
    if spacing <= 0:
        raise ValueError("spacing phải dương")
    patterns = []
    for cell in cells:
        _, base = min_width(list(cell.boundary))
        region = shapely.Polygon(cell.boundary).buffer(TOLERANCE)
        found = [(a, _zigzag(cell.boundary, region, a, spacing)) for a in (base, base + math.pi / 2)]
        found = [(a, p) for a, p in found if p] or [(math.pi / 2, _zigzag(cell.boundary, region, math.pi / 2, spacing))]
        if not found[0][1]:
            raise ValueError(f"ô {cell.id} không đơn điệu theo x")
        for angle, waypoints in found:
            for path in (tuple(waypoints), tuple(reversed(waypoints))):
                patterns.append(SweepPattern(cell.id, path, angle, path_time(path)))
    return patterns


def cost_matrix(polygon: Polygon, patterns: list[SweepPattern]) -> list[list[float]]:
    """Chi phí đường ngắn nhất tránh lỗ (visibility graph), xem GTSPInstance.transfer."""
    raise NotImplementedError("C: visibility graph")
