"""BẢN TẠM của phần B, để C chạy được ablation và demo trên đa giác có lỗ.

Khi B cài xong ccpp/decompose.py thì xoá file này; load_part_b() tự dùng bản của B.

Đường quét thẳng đứng đi từ trái sang phải. Giữa hai hoành độ đỉnh liên tiếp, giao
với vùng tự do là các khoảng không đổi cấu trúc. Hai khoảng ở hai lát kề nhau thuộc
cùng một ô khi và chỉ khi chúng chỉ nối với nhau (1-1).
"""

import math
import random

import shapely

from ccpp import decompose as part_b
from ccpp.sweep import signed_area
from ccpp.types import Cell, Point, Polygon, Ring

EPS = 1e-9  # m; hoành độ gần nhau hơn mức này coi là bằng nhau


def _snap(values: list[float]) -> dict[float, float]:
    """Gộp các hoành độ lệch nhau <= EPS để không sinh lát mỏng giả."""
    snapped: dict[float, float] = {}
    last = -math.inf
    for x in sorted(set(values)):
        if x - last > EPS:
            last = x
        snapped[x] = last
    return snapped


def _y_at(edge: tuple[Point, Point], x: float) -> float:
    (x0, y0), (x1, y1) = edge
    if x == x0:
        return y0
    if x == x1:
        return y1
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def _clean(ring: list[Point]) -> Ring:
    """Bỏ điểm trùng và điểm nằm giữa hai điểm thẳng hàng."""
    changed = True
    while changed and len(ring) > 3:
        changed = False
        for i, b in enumerate(ring):
            a, c = ring[i - 1], ring[(i + 1) % len(ring)]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if math.dist(a, b) <= EPS or abs(cross) <= EPS * max(math.dist(a, c), EPS):
                del ring[i]
                changed = True
                break
    return tuple(ring)


def decompose(polygon: Polygon) -> list[Cell]:
    """Boustrophedon decomposition. Tổng diện tích các ô = diện tích đa giác.

    Mọi ô đơn điệu theo trục x.
    """
    rings = [polygon.outer, *polygon.holes]
    snap = _snap([x for ring in rings for x, _ in ring])
    starts: dict[float, list[tuple[Point, Point]]] = {}
    for ring in rings:
        points = [(snap[x], y) for x, y in ring]
        for a, b in zip(points, points[1:] + points[:1]):
            if a[0] != b[0]:  # cạnh thẳng đứng nằm trọn trên một sự kiện
                a, b = min(a, b), max(a, b)
                starts.setdefault(a[0], []).append((a, b))

    xs = sorted(set(snap.values()))
    finished: list[tuple[list[Point], list[Point]]] = []  # (chuỗi dưới, chuỗi trên)
    active: list[tuple[Point, Point]] = []
    previous: list[tuple[float, float, tuple]] = []  # (dưới, trên, ô) tại mép phải lát trước
    for left, right in zip(xs, xs[1:]):
        active = [e for e in active if e[1][0] > left] + starts.get(left, [])
        middle = (left + right) / 2
        active.sort(key=lambda e: _y_at(e, middle))
        intervals = [
            (_y_at(lo, left), _y_at(hi, left), lo, hi) for lo, hi in zip(active[::2], active[1::2])
        ]

        # Khoảng i (trái) và j (phải) kề nhau nếu chung một đoạn có độ dài dương.
        # Hai danh sách đều tăng theo y nên quét hai con trỏ.
        right_of: list[list[int]] = [[] for _ in previous]
        left_of: list[list[int]] = [[] for _ in intervals]
        i = j = 0
        while i < len(previous) and j < len(intervals):
            lo = max(previous[i][0], intervals[j][0])
            hi = min(previous[i][1], intervals[j][1])
            if hi - lo > EPS:
                right_of[i].append(j)
                left_of[j].append(i)
            if previous[i][1] < intervals[j][1]:
                i += 1
            else:
                j += 1

        current = []
        for j, (y_lo, y_hi, lo, hi) in enumerate(intervals):
            if len(left_of[j]) == 1 and len(right_of[left_of[j][0]]) == 1:
                cell = previous[left_of[j][0]][2]
            else:
                cell = ([], [])
                finished.append(cell)
            end_lo, end_hi = _y_at(lo, right), _y_at(hi, right)
            cell[0].extend([(left, y_lo), (right, end_lo)])
            cell[1].extend([(left, y_hi), (right, end_hi)])
            current.append((end_lo, end_hi, cell))
        previous = current

    return [
        Cell(i, _clean(lower + upper[::-1]))
        for i, (lower, upper) in enumerate(finished)
    ]


def _star(center: Point, radius: float, n: int, roughness: float, rng: random.Random) -> Ring:
    """Đa giác hình sao CCW: góc tăng dần, hai góc liền nhau cách < 180 độ nên luôn đơn."""
    ring = []
    for i in range(n):
        angle = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / n
        r = radius * rng.uniform(1 - roughness, 1)
        ring.append((center[0] + r * math.cos(angle), center[1] + r * math.sin(angle)))
    return tuple(ring)


def random_polygon(
    n_vertices: int, n_holes: int, seed: int, radius: float = 60.0, clearance: float = 1.0
) -> Polygon:
    """Đa giác ngẫu nhiên có lỗ; cùng seed phải cho cùng kết quả.

    n_vertices là TỔNG số đỉnh (biên ngoài và lỗ), như n trong định nghĩa bài toán.
    Lỗ được đặt bằng rejection sampling, cách nhau và cách biên ít nhất `clearance` m;
    đặt mãi không được thì thu nhỏ lỗ dần (và cả khoảng hở theo cùng tỉ lệ).
    """
    if n_holes < 0 or n_vertices < 3 * (n_holes + 1):
        raise ValueError("cần ít nhất 3 đỉnh cho biên ngoài và cho mỗi lỗ")
    rng = random.Random(seed)
    # Khoảng 6 đỉnh mỗi lỗ nếu đủ, phần còn lại cho biên ngoài (tối thiểu 1/3 tổng số).
    per_hole = 0
    if n_holes:
        per_hole = max(3, min(6, (n_vertices - max(3, n_vertices // 3)) // n_holes))
    outer = _star((0.0, 0.0), radius, n_vertices - per_hole * n_holes, 0.4, rng)
    if signed_area(outer) <= 0:
        raise AssertionError("biên ngoài phải CCW")

    shell = shapely.Polygon(outer)
    placed: list = []
    holes: list[Ring] = []
    size, failures = 0.35 * math.sqrt(shell.area / (n_holes + 1)), 0
    while len(holes) < n_holes:
        center = (rng.uniform(-radius, radius), rng.uniform(-radius, radius))
        hole = _star(center, size * rng.uniform(0.5, 1), per_hole, 0.5, rng)
        gap = min(clearance, size / 4)
        shape = shapely.Polygon(hole).buffer(gap)
        if shell.contains(shape) and not any(shape.intersects(other) for other in placed):
            placed.append(shapely.Polygon(hole))
            holes.append(hole[::-1])
            failures = 0
        else:
            failures += 1
            if failures == 200:
                size, failures = size * 0.8, 0
    return Polygon(outer, tuple(holes))


def load_part_b():
    """(decompose, random_polygon, tên nguồn): dùng bản của B nếu cả hai hàm đã được cài."""
    square = Polygon(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
    try:
        part_b.decompose(square)
        part_b.random_polygon(6, 0, 0)
    except NotImplementedError:
        return decompose, random_polygon, "decompose_tmp"
    return part_b.decompose, part_b.random_polygon, "decompose"
