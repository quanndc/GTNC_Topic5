"""Phụ trách: C."""

from ccpp.types import Cell, Point, Polygon, SweepPattern


def min_width(points: list[Point]) -> tuple[float, float]:
    """Rotating calipers: trả về (bề rộng nhỏ nhất, góc đường quét ít quay nhất)."""
    raise NotImplementedError("C: rotating calipers")


def sweep_patterns(cells: list[Cell], spacing: float) -> list[SweepPattern]:
    """Các phương án zig-zag của mọi ô; spacing là bề rộng vệt quét."""
    raise NotImplementedError("C: sinh đường zig-zag")


def cost_matrix(polygon: Polygon, patterns: list[SweepPattern]) -> list[list[float]]:
    """Chi phí đường ngắn nhất tránh lỗ (visibility graph), xem GTSPInstance.transfer."""
    raise NotImplementedError("C: visibility graph")
