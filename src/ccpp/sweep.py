"""Hướng quét, đường zig-zag và đường nối tránh lỗ (visibility graph). Phụ trách: C."""

import math
from collections.abc import Sequence

import numpy as np
import shapely

from ccpp.cost import A_MAX, V_MAX, path_time
from ccpp.types import Cell, Point, Polygon, Ring, SweepPattern

EPS = 1e-9
MIN_SINE = 0.2  # full_coverage: không chia dày quá 1 / MIN_SINE lần
SLACK = 1e-6  # m; dung sai khi hỏi "đoạn thẳng có nằm trong vùng tự do không"


def signed_area(ring: Ring) -> float:
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def rotate(points: Ring, angle: float) -> Ring:
    """Quay quanh gốc toạ độ, ngược chiều kim đồng hồ."""
    if angle == 0.0:
        return tuple(points)
    c, s = math.cos(angle), math.sin(angle)
    return tuple((c * x - s * y, s * x + c * y) for x, y in points)


# --- Bề rộng nhỏ nhất -------------------------------------------------------------


def convex_hull(points: Sequence[Point]) -> list[Point]:
    """Andrew monotone chain, O(n log n). Trả về CCW, không có điểm thẳng hàng."""
    ordered = sorted(set(points))
    if len(ordered) < 3:
        return ordered

    def half(sequence):
        chain: list[Point] = []
        for p in sequence:
            while len(chain) > 1 and _cross(chain[-2], chain[-1], p) <= 0:
                chain.pop()
            chain.append(p)
        return chain[:-1]

    return half(ordered) + half(reversed(ordered))


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def min_width(points: list[Point]) -> tuple[float, float]:
    """Rotating calipers: trả về (bề rộng nhỏ nhất, góc đường quét ít quay nhất).

    Bề rộng nhỏ nhất của đa giác lồi luôn đạt được khi một trong hai đường kẹp chứa
    một cạnh. Điểm đối cực chỉ tiến một chiều nên sau bao lồi tốn O(n).
    Góc trả về nằm trong [0, pi): đường quét song song với cạnh đó.
    """
    hull = convex_hull(points)
    n = len(hull)
    if n < 3:
        if n < 2:
            return 0.0, 0.0
        (x0, y0), (x1, y1) = hull
        return 0.0, math.atan2(y1 - y0, x1 - x0) % math.pi
    best = (math.inf, 0.0)
    k = 1
    for i in range(n):
        a, b = hull[i], hull[(i + 1) % n]
        while _cross(a, b, hull[(k + 1) % n]) > _cross(a, b, hull[k]):
            k = (k + 1) % n
        width = _cross(a, b, hull[k]) / math.dist(a, b)
        if width < best[0]:
            best = (width, _normalize(math.atan2(b[1] - a[1], b[0] - a[0])))
    return best


# --- Zig-zag trong một ô ----------------------------------------------------------


def _normalize(angle: float) -> float:
    angle %= math.pi
    return 0.0 if math.pi - angle < EPS else angle


def _is_monotone(heights: Sequence[float]) -> bool:
    """Vòng tung độ chỉ lên một lần và xuống một lần (cho phép đoạn nằm ngang)."""
    n = len(heights)
    start = min(range(n), key=heights.__getitem__)
    top = -math.inf
    falling = False
    for i in range(n + 1):
        h = heights[(start + i) % n]
        if not falling:
            if h < top - EPS:
                falling, top = True, h
            else:
                top = max(top, h)
        elif h > top + EPS:
            return False
        else:
            top = min(top, h)
    return True


def sweep_directions(cell: Cell) -> list[tuple[float, float]]:
    """[(bề cao vuông góc với đường quét, góc)], tăng dần theo bề cao.

    Chỉ xét góc song song với cạnh của ô, và chỉ giữ góc mà mọi đường quét cắt ô
    theo đúng một đoạn (ô đơn điệu theo pháp tuyến). Ô sinh bởi decompose luôn có ít
    nhất một góc như vậy: tập hướng đơn điệu khác rỗng và đầu mút của nó là pháp tuyến
    của một cạnh.
    """
    ring = cell.boundary
    angles: list[float] = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        angle = _normalize(math.atan2(b[1] - a[1], b[0] - a[0]))
        if all(abs(angle - other) > EPS for other in angles):
            angles.append(angle)
    result = []
    for angle in angles:
        heights = [y for _, y in rotate(ring, -angle)]
        if _is_monotone(heights):
            result.append((max(heights) - min(heights), angle))
    if not result:
        raise ValueError(f"ô {cell.id} không đơn điệu theo pháp tuyến của cạnh nào")
    return sorted(result)


def _crossing(ring: Ring, y: float) -> tuple[float, float]:
    """Hai đầu của đoạn cắt giữa ô và đường ngang y."""
    xs = [
        a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        for a, b in zip(ring, ring[1:] + ring[:1])
        if (a[1] <= y) != (b[1] <= y)
    ]
    return min(xs), max(xs)


def full_coverage_factor(ring: Ring) -> float:
    """sin của góc nhỏ nhất giữa đường quét (nằm ngang) và các cạnh bên của ô.

    Khoảng cách lượt <= spacing * giá trị này thì ô được phủ kín (mệnh đề trong báo cáo).
    Cạnh ngang ở đáy và đỉnh không tính; cạnh ngang ở lưng chừng cho giá trị 0.
    """
    bottom, top = min(y for _, y in ring), max(y for _, y in ring)
    sines = [1.0]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        flat = abs(a[1] - b[1]) <= EPS
        if flat and min(abs(a[1] - bottom), abs(a[1] - top)) <= EPS:
            continue
        sines.append(0.0 if flat else abs(b[1] - a[1]) / math.dist(a, b))
    return min(sines)


def _taut(points: list[Point], side: int) -> list[Point]:
    """Kéo căng đường đi theo biên phải (side=1) hoặc trái (side=-1), điểm tăng theo y."""
    path: list[Point] = []
    for p in points:
        while len(path) > 1 and side * _cross(path[-2], path[-1], p) >= 0:
            path.pop()
        path.append(p)
    return path


def _zigzag(ring: Ring, spacing: float, first_side: int) -> list[Point]:
    """Zig-zag với đường quét nằm ngang, từ dưới lên. first_side = 1: kết thúc lượt đầu ở bên phải.

    Hai lượt liền nhau được nối bằng đường ngắn nhất bám biên ô, không cắt ra ngoài.
    """
    heights = [y for _, y in ring]
    bottom, top = min(heights), max(heights)
    lanes = max(1, math.ceil((top - bottom) / spacing - EPS))
    step = (top - bottom) / lanes
    ys = [bottom + (k + 0.5) * step for k in range(lanes)]

    # Tách biên (CCW) thành chuỗi phải (đi lên) và chuỗi trái (đảo lại để cũng đi lên).
    n, start, end = len(ring), heights.index(bottom), heights.index(top)
    right = [ring[(start + i) % n] for i in range((end - start) % n + 1)]
    left = [ring[(start - i) % n] for i in range((start - end) % n + 1)]
    inside = shapely.Polygon(ring).buffer(SLACK, join_style="mitre")

    path: list[Point] = []
    side = first_side
    for k, y in enumerate(ys):
        ends = [(x, y) for x in _crossing(ring, y)]
        path.extend(ends if side == 1 else ends[::-1])
        if k + 1 < lanes:
            target = (_crossing(ring, ys[k + 1])[1 if side == 1 else 0], ys[k + 1])
            chain = right if side == 1 else left
            corners = [p for p in chain if y + EPS < p[1] <= ys[k + 1] + EPS]
            follow = [path[-1], *corners, target]
            short = _taut(follow, side)
            if not inside.covers(shapely.LineString(short)):
                short = follow
            path.extend(short[1:-1])
        side = -side
    result = path[:1]
    for p in path[1:]:
        if math.dist(p, result[-1]) > EPS:
            result.append(p)
    return result


def sweep_patterns(
    cells: list[Cell],
    spacing: float,
    max_directions: int | None = None,
    angle: float | None = None,
    full_coverage: bool = False,
) -> list[SweepPattern]:
    """Các phương án zig-zag của mọi ô; spacing là bề rộng vệt quét.

    Mỗi góc quét hợp lệ cho 4 phương án: lượt đầu sang phải / sang trái, đi xuôi /
    đi ngược. max_directions giới hạn số góc mỗi ô, ưu tiên bề cao nhỏ (ít lượt nhất);
    angle ép mọi ô dùng chung một góc (báo lỗi nếu ô không đơn điệu theo góc đó).
    full_coverage=True chia lượt dày hơn, spacing * full_coverage_factor, để bù cạnh
    xiên. Phủ kín được bảo đảm khi hệ số >= MIN_SINE; nhỏ hơn thì chỉ chia tới MIN_SINE.
    """
    if spacing <= 0:
        raise ValueError("spacing phải dương")
    patterns = []
    for cell in cells:
        seen = set()
        if angle is None:
            angles = [a for _, a in sweep_directions(cell)[:max_directions]]
        elif _is_monotone([y for _, y in rotate(cell.boundary, -angle)]):
            angles = [angle]
        else:
            raise ValueError(f"ô {cell.id} không đơn điệu với góc quét {angle}")
        for direction in angles:
            ring = rotate(cell.boundary, -direction)
            step = spacing * max(full_coverage_factor(ring), MIN_SINE) if full_coverage else spacing
            for first_side in (1, -1):
                path = rotate(tuple(_zigzag(ring, step, first_side)), direction)
                for waypoints in (path, path[::-1]):
                    if waypoints not in seen:  # ô chỉ có một lượt thì lật = đảo
                        seen.add(waypoints)
                        patterns.append(SweepPattern(cell.id, waypoints, direction, path_time(waypoints)))
    return patterns


# --- Đường nối tránh lỗ -----------------------------------------------------------


def _segment_times(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """segment_time cho mọi cặp điểm (a[i], b[j])."""
    d = np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1])
    return np.where(d < V_MAX**2 / A_MAX, 2 * np.sqrt(d / A_MAX), V_MAX / A_MAX + d / V_MAX)


class VisibilityGraph:
    """Đường nối tránh lỗ: nhanh nhất trong các đường chỉ đổi hướng tại đỉnh lõm.

    Đỉnh đồ thị là các đỉnh lõm của vùng tự do (gồm đỉnh lồi của lỗ), như bài báo.
    Đường ngắn nhất theo ĐỘ DÀI chỉ gãy tại các đỉnh này. Với THỜI GIAN có dừng ở mỗi
    đỉnh thì đây là một lựa chọn mô hình: gãy ít lần hơn ở điểm khác đôi khi nhanh hơn.
    Trọng số cạnh là segment_time, nên kết quả không bao giờ chậm hơn đường ngắn nhất.
    Tiền xử lý O(r^2 n) phép kiểm tra nhìn thấy và O(r^3) Floyd-Warshall, r = số đỉnh lõm.
    """

    def __init__(self, polygon: Polygon):
        free = shapely.Polygon(polygon.outer, polygon.holes)
        if not free.is_valid:
            raise ValueError("đa giác không hợp lệ: " + shapely.is_valid_reason(free))
        self._free = free.buffer(SLACK, join_style="mitre")
        shapely.prepare(self._free)
        nodes = []
        for ring, orientation in [(polygon.outer, 1), *((h, -1) for h in polygon.holes)]:
            if signed_area(ring) * orientation < 0:
                ring = ring[::-1]
            # Vùng tự do luôn ở bên trái, nên rẽ phải = đỉnh lõm.
            nodes += [
                b for a, b, c in zip(ring[-1:] + ring[:-1], ring, ring[1:] + ring[:1]) if _cross(a, b, c) < 0
            ]
        self.nodes = np.array(nodes, dtype=float).reshape(-1, 2)
        r = len(nodes)
        self.dist = self._direct(self.nodes, self.nodes)
        np.fill_diagonal(self.dist, 0.0)
        # step[i][j]: đỉnh kế tiếp sau i trên đường tới j
        self.step = np.tile(np.arange(r), (r, 1))
        for k in range(r):
            through = self.dist[:, k, None] + self.dist[None, k, :]
            better = through < self.dist - EPS
            self.dist = np.where(better, through, self.dist)
            self.step = np.where(better, self.step[:, k, None], self.step)

    def _direct(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        """Thời gian bay thẳng giữa mọi cặp; inf nếu bị che."""
        if not len(a) or not len(b):
            return np.full((len(a), len(b)), math.inf)
        ends = np.empty((len(a), len(b), 2, 2))
        ends[:, :, 0], ends[:, :, 1] = a[:, None], b[None]
        visible = shapely.covers(self._free, shapely.linestrings(ends.reshape(-1, 2, 2)))
        return np.where(visible.reshape(len(a), len(b)), _segment_times(a, b), math.inf)

    def times(self, sources: Sequence[Point], targets: Sequence[Point]) -> np.ndarray:
        """Ma trận thời gian từ mỗi source đến mỗi target."""
        a, b = (np.array(p, dtype=float).reshape(-1, 2) for p in (sources, targets))
        best = self._direct(a, b)
        if len(self.nodes):
            head, tail = self._direct(a, self.nodes), self._direct(b, self.nodes)
            # reach[i][k]: từ source i tới đỉnh lõm k
            reach = np.stack([(head + column).min(axis=1) for column in self.dist.T], axis=1)
            for j, column in enumerate(tail):
                best[:, j] = np.minimum(best[:, j], (reach + column).min(axis=1))
        return best

    def path(self, source: Point, target: Point) -> list[Point]:
        """Đường đi ứng với times([source], [target])."""
        a, b = np.array([source], dtype=float), np.array([target], dtype=float)
        direct = self._direct(a, b)[0, 0]
        if len(self.nodes):
            total = self._direct(a, self.nodes)[0][:, None] + self.dist + self._direct(b, self.nodes)[0][None]
            i, j = np.unravel_index(np.argmin(total), total.shape)
            if total[i, j] < direct:
                nodes = [i]
                while nodes[-1] != j:
                    nodes.append(self.step[nodes[-1], j])
                return [source, *(tuple(map(float, self.nodes[k])) for k in nodes), target]
        if not math.isfinite(direct):
            raise ValueError("không có đường đi: vùng tự do không liên thông hoặc điểm nằm ngoài")
        return [source, target]


def cost_matrix(polygon: Polygon, patterns: list[SweepPattern]) -> list[list[float]]:
    """Chi phí đường ngắn nhất tránh lỗ (visibility graph), xem GTSPInstance.transfer."""
    exits = list(dict.fromkeys(p.exit for p in patterns))
    entries = list(dict.fromkeys(p.entry for p in patterns))
    times = VisibilityGraph(polygon).times(exits, entries)
    row = {p: i for i, p in enumerate(exits)}
    column = {p: i for i, p in enumerate(entries)}
    matrix = times[np.ix_([row[p.exit] for p in patterns], [column[p.entry] for p in patterns])]
    cell = np.array([p.cell_id for p in patterns])
    matrix[cell[:, None] == cell[None, :]] = math.inf
    return matrix.tolist()
