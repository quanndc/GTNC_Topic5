"""Hàm chi phí dùng chung cho mọi bước, để các phương pháp so sánh công bằng.

Nguồn: mô hình thời gian bay tăng-giảm tốc (segment_time) và giá trị V_MAX, A_MAX
theo polygon_coverage_planning của ETH Zürich ASL (path_cost_functions.cc,
benchmark-test.cpp; GPL-3.0). Viết lại bằng Python, không chép mã.
"""

import math
from collections.abc import Sequence

from ccpp.types import GTSPInstance, Point

V_MAX = 3.0  # m/s, bằng giá trị trong benchmark của repo tham khảo
A_MAX = 1.0  # m/s^2


def path_length(path: Sequence[Point]) -> float:
    return sum(math.dist(a, b) for a, b in zip(path, path[1:]))


def segment_time(distance: float, v_max: float = V_MAX, a_max: float = A_MAX) -> float:
    """Thời gian bay một đoạn thẳng, xuất phát và kết thúc ở vận tốc 0."""
    ramp_distance = v_max**2 / a_max  # tăng tốc + giảm tốc
    if distance < ramp_distance:
        return 2.0 * math.sqrt(distance / a_max)
    return v_max / a_max + distance / v_max


def path_time(path: Sequence[Point], v_max: float = V_MAX, a_max: float = A_MAX) -> float:
    return sum(segment_time(math.dist(a, b), v_max, a_max) for a, b in zip(path, path[1:]))


def tour_cost(instance: GTSPInstance, tour: Sequence[int]) -> float:
    """Tổng chi phí chu trình kín; báo lỗi nếu tour không ghé mỗi ô đúng một lần."""
    visited = sorted(instance.patterns[i].cell_id for i in tour)
    if visited != sorted(instance.clusters):
        raise ValueError("tour phải chọn đúng một pattern cho mỗi ô")
    inside = sum(instance.patterns[i].cost for i in tour)
    if len(tour) < 2:
        return inside
    return inside + sum(instance.transfer[i][j] for i, j in zip(tour, [*tour[1:], tour[0]]))
