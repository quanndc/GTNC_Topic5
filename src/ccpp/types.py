"""Kiểu dữ liệu chung. Đổi file này thì phải báo cả nhóm.

Quy ước: đơn vị mét; vòng đa giác KHÔNG lặp lại đỉnh đầu ở cuối;
biên ngoài ngược chiều kim đồng hồ (CCW), lỗ thuận chiều (CW).
"""

from dataclasses import dataclass

Point = tuple[float, float]
Ring = tuple[Point, ...]


@dataclass(frozen=True)
class Polygon:
    outer: Ring
    holes: tuple[Ring, ...] = ()


@dataclass(frozen=True)
class Cell:
    """Một ô sau phân rã: đa giác đơn, không lỗ, CCW."""

    id: int
    boundary: Ring


@dataclass(frozen=True)
class SweepPattern:
    """Một phương án quét của một ô (một đỉnh trong đồ thị GTSP)."""

    cell_id: int
    waypoints: tuple[Point, ...]
    angle: float  # hướng của đường quét, radian
    cost: float  # chi phí quét bên trong ô

    @property
    def entry(self) -> Point:
        return self.waypoints[0]

    @property
    def exit(self) -> Point:
        return self.waypoints[-1]


@dataclass(frozen=True)
class GTSPInstance:
    """Đầu vào của mọi solver.

    transfer[i][j]: chi phí đi từ exit của pattern i đến entry của pattern j,
    bằng inf nếu hai pattern cùng ô. Ma trận có thể KHÔNG đối xứng.
    """

    patterns: tuple[SweepPattern, ...]
    transfer: tuple[tuple[float, ...], ...]

    @property
    def clusters(self) -> dict[int, list[int]]:
        """cell_id -> chỉ số các pattern của ô đó."""
        result: dict[int, list[int]] = {}
        for index, pattern in enumerate(self.patterns):
            result.setdefault(pattern.cell_id, []).append(index)
        return result


@dataclass(frozen=True)
class Solution:
    """tour: chỉ số pattern theo thứ tự đi, mỗi ô đúng một lần (chu trình kín)."""

    tour: tuple[int, ...]
    cost: float
