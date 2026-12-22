"""Phụ trách: B. Phân rã boustrophedon (Choset 2000) bằng đường quét đứng x = X.

Giữa hai "sự kiện" liên tiếp, vùng tự do trên đường quét là các khoảng nằm giữa cặp cạnh
(0,1), (2,3), ... của danh sách cạnh đang cắt, xếp từ dưới lên. Một ô kéo dài qua sự kiện
khi khoảng bên trái và khoảng bên phải chồng nhau đúng một-một; ngược lại thì đóng và mở ô.
"""

import math
import random
from bisect import bisect_left, insort
from typing import NamedTuple

from ccpp.types import Cell, Point, Polygon, Ring

EPS = 1e-9


class _Edge(NamedTuple):
    """Cạnh không thẳng đứng, x0 < x1."""

    x0: float
    y0: float
    x1: float
    y1: float

    def y_at(self, x: float) -> float:
        if x == self.x0:
            return self.y0
        if x == self.x1:
            return self.y1
        return self.y0 + (self.y1 - self.y0) * (x - self.x0) / (self.x1 - self.x0)

    @property
    def slope(self) -> float:
        return (self.y1 - self.y0) / (self.x1 - self.x0)


class _Event(NamedTuple):
    """Một đỉnh, hoặc chuỗi cạnh đứng liền nhau; luôn có đúng hai cạnh không đứng kề nó."""

    x: float
    y_low: float
    starts: list[_Edge]
    ends: list[_Edge]


def _ring_area(ring) -> float:
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, [*ring[1:], ring[0]])) / 2


def _events(ring: Ring) -> list[_Event]:
    n = len(ring)
    # bắt đầu ở một đỉnh mà cạnh đi vào nó không đứng, để không cắt đôi chuỗi đứng
    first = next((i for i in range(n) if ring[i - 1][0] != ring[i][0]), None)
    if n < 3 or first is None:
        raise ValueError("vòng đa giác suy biến")
    pts = ring[first:] + ring[:first]
    events = []
    i = 0
    while i < n:
        j = i
        while j + 1 < n and pts[j + 1][0] == pts[i][0]:
            j += 1
        x = pts[i][0]
        event = _Event(x, min(p[1] for p in pts[i : j + 1]), [], [])
        for near, far in ((pts[i], pts[i - 1]), (pts[j], pts[(j + 1) % n])):
            if far[0] > x:
                event.starts.append(_Edge(x, near[1], far[0], far[1]))
            else:
                event.ends.append(_Edge(far[0], far[1], x, near[1]))
        events.append(event)
        i = j + 1
    return events


def _pairs_touched(active: list[_Edge], event: _Event, count: int) -> list[tuple[_Edge, _Edge]]:
    """Các khoảng (cạnh dưới, cạnh trên) mà sự kiện chạm tới; count = số cạnh của nó trong active."""
    x = event.x
    low = bisect_left(active, event.y_low - EPS, key=lambda e: e.y_at(x))
    if count:
        indices = range(low // 2, (low + count - 1) // 2 + 1)
    else:
        indices = range(low // 2, low // 2 + 1) if low % 2 else range(0)
    return [(active[2 * k], active[2 * k + 1]) for k in indices]


def _append(chain: list[Point], point: Point) -> None:
    if not chain or math.dist(chain[-1], point) > EPS:
        chain.append(point)


def decompose(polygon: Polygon) -> list[Cell]:
    """Boustrophedon decomposition. Tổng diện tích các ô = diện tích đa giác.

    Đầu vào phải hợp lệ: các vòng đơn, lỗ nằm trong biên ngoài, không vòng nào chạm nhau.
    Mỗi ô đơn điệu theo x (một đường đứng cắt ô thành một đoạn) nhưng không nhất thiết lồi.
    """
    by_x: dict[float, list[_Event]] = {}
    for ring in (polygon.outer, *polygon.holes):
        for event in _events(ring):
            by_x.setdefault(event.x, []).append(event)

    # shortcut: list + bisect cho O(log n) phép so sánh, nhưng chèn/xóa dời bộ nhớ O(n);
    # thay bằng cây cân bằng nếu n lên tới cỡ 10^5.
    active: list[_Edge] = []
    open_cells: dict[_Edge, tuple[_Edge, list[Point], list[Point]]] = {}  # cạnh dưới -> (cạnh trên, chuỗi dưới, chuỗi trên)
    cells: list[Cell] = []

    for x in sorted(by_x):
        events = sorted(by_x[x], key=lambda e: e.y_low)
        old: dict[_Edge, _Edge] = {}
        for event in events:
            old.update(_pairs_touched(active, event, len(event.ends)))

        for event in events:
            for edge in event.ends:
                low = bisect_left(active, edge.y_at(x) - EPS, key=lambda e: e.y_at(x))
                del active[active.index(edge, low)]
        for event in events:
            for edge in event.starts:
                insort(active, edge, key=lambda e: (e.y_at(x), e.slope))

        new: dict[_Edge, _Edge] = {}
        for event in events:
            new.update(_pairs_touched(active, event, len(event.starts)))

        # khoảng trái và khoảng phải đều rời nhau và xếp từ dưới lên, nên quét hai con trỏ
        left = sorted(old.items(), key=lambda p: p[0].y_at(x))
        right = sorted(new.items(), key=lambda p: (p[0].y_at(x), p[0].slope))
        overlaps: list[tuple[int, int]] = []
        i = j = 0
        while i < len(left) and j < len(right):
            top_l, top_r = left[i][1].y_at(x), right[j][1].y_at(x)
            if min(top_l, top_r) - max(left[i][0].y_at(x), right[j][0].y_at(x)) > EPS:
                overlaps.append((i, j))
            if top_l < top_r:
                i += 1
            else:
                j += 1
        degree_l = _degrees(overlaps, 0, len(left))
        degree_r = _degrees(overlaps, 1, len(right))
        keep = {j: i for i, j in overlaps if degree_l[i] == 1 and degree_r[j] == 1}

        popped = [open_cells.pop(bottom) for bottom, _ in left]
        continued = set(keep.values())
        for i, (bottom, top) in enumerate(left):
            if i not in continued:
                _, lower, upper = popped[i]
                _append(lower, (x, bottom.y_at(x)))
                _append(upper, (x, top.y_at(x)))
                _close(cells, lower, upper)

        for j, (bottom, top) in enumerate(right):
            if j not in keep:
                open_cells[bottom] = (top, [(x, bottom.y_at(x))], [(x, top.y_at(x))])
                continue
            old_bottom, old_top = left[keep[j]]
            _, lower, upper = popped[keep[j]]
            if old_bottom != bottom:
                _append(lower, (x, old_bottom.y_at(x)))
                _append(lower, (x, bottom.y_at(x)))
            if old_top != top:
                _append(upper, (x, old_top.y_at(x)))
                _append(upper, (x, top.y_at(x)))
            open_cells[bottom] = (top, lower, upper)

    expected = abs(_ring_area(polygon.outer)) - sum(abs(_ring_area(h)) for h in polygon.holes)
    total = sum(_ring_area(c.boundary) for c in cells)
    if open_cells or not math.isclose(total, expected, rel_tol=1e-7, abs_tol=1e-7):
        raise ValueError("phân rã không khớp diện tích: đa giác đầu vào không hợp lệ")
    return cells


def _degrees(overlaps: list[tuple[int, int]], side: int, size: int) -> list[int]:
    degrees = [0] * size
    for pair in overlaps:
        degrees[pair[side]] += 1
    return degrees


def _close(cells: list[Cell], lower: list[Point], upper: list[Point]) -> None:
    ring: list[Point] = []
    for point in (*lower, *reversed(upper)):  # dưới trái->phải, trên phải->trái: CCW
        _append(ring, point)
    if math.dist(ring[0], ring[-1]) <= EPS:
        ring.pop()
    cells.append(Cell(len(cells), tuple(ring)))


def _star(rng: random.Random, n: int, cx: float, cy: float, r_min: float, r_max: float) -> Ring:
    """Đa giác hình sao (luôn đơn), CCW: góc chia đều có nhiễu, bán kính ngẫu nhiên."""
    points = []
    for i in range(n):
        angle = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / n
        radius = rng.uniform(r_min, r_max)
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return tuple(points)


def random_polygon(n_vertices: int, n_holes: int, seed: int) -> Polygon:
    """Đa giác ngẫu nhiên có lỗ, tổng cộng n_vertices đỉnh; cùng seed cho cùng kết quả.

    Cần n_vertices >= 3 * n_holes + 8 khi có lỗ (>= 3 khi không lỗ).
    """
    if n_holes < 0 or n_vertices < (3 * n_holes + 8 if n_holes else 3):
        raise ValueError("không đủ đỉnh cho số lỗ yêu cầu")
    rng = random.Random(seed)
    size = 100.0
    per_hole = max(3, n_vertices // (n_holes + 1)) if n_holes else 0
    per_hole = min(per_hole, (n_vertices - 8) // n_holes) if n_holes else 0
    outer = _star(rng, n_vertices - per_hole * n_holes, 0.0, 0.0, 0.7 * size, size)

    holes = []
    if n_holes:
        # lỗ đặt trong các ô lưới riêng của hình vuông nửa cạnh 0.38R: nằm gọn trong biên, không chạm nhau
        half = 0.38 * size
        grid = math.ceil(math.sqrt(n_holes))
        step = 2 * half / grid
        for slot in rng.sample(range(grid * grid), n_holes):
            row, column = divmod(slot, grid)
            cx, cy = -half + (column + 0.5) * step, -half + (row + 0.5) * step
            holes.append(_star(rng, per_hole, cx, cy, 0.2 * step, 0.45 * step)[::-1])  # CW
    return Polygon(outer, tuple(holes))
