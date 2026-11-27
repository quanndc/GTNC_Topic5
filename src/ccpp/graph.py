"""Dựng đồ thị GTSP (cụm = ô, đỉnh = phương án quét). Phụ trách: A."""

import math
from collections.abc import Sequence

from ccpp.cost import segment_time
from ccpp.types import GTSPInstance, SweepPattern


def straight_line_transfer(patterns: Sequence[SweepPattern]) -> list[list[float]]:
    """Chi phí bay thẳng giữa các pattern, BỎ QUA lỗ.

    Dùng tạm khi chưa có cost_matrix (visibility graph) của C.
    """
    return [
        [
            math.inf if a.cell_id == b.cell_id else segment_time(math.dist(a.exit, b.entry))
            for b in patterns
        ]
        for a in patterns
    ]


def build_instance(
    patterns: Sequence[SweepPattern], transfer: Sequence[Sequence[float]]
) -> GTSPInstance:
    """Ghép pattern và ma trận chi phí thành instance, kiểm tra tính hợp lệ."""
    n = len(patterns)
    if n == 0:
        raise ValueError("không có pattern nào")
    if len(transfer) != n or any(len(row) != n for row in transfer):
        raise ValueError("ma trận chi phí phải là n x n")
    for a, row in zip(patterns, transfer):
        if not (math.isfinite(a.cost) and a.cost >= 0):
            raise ValueError("chi phí trong ô phải hữu hạn và không âm")
        for b, value in zip(patterns, row):
            if a.cell_id == b.cell_id:
                if value != math.inf:
                    raise ValueError("chi phí giữa hai pattern cùng ô phải là inf")
            elif not (math.isfinite(value) and value >= 0):
                raise ValueError("chi phí giữa hai ô phải hữu hạn và không âm")
    return GTSPInstance(tuple(patterns), tuple(tuple(row) for row in transfer))


def optimality_gap(cost: float, optimal: float) -> float:
    """(cost - optimal) / optimal."""
    return (cost - optimal) / optimal
