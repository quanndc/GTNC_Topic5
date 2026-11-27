"""Phụ trách: B."""

from ccpp.types import Cell, Polygon


def decompose(polygon: Polygon) -> list[Cell]:
    """Boustrophedon decomposition. Tổng diện tích các ô = diện tích đa giác."""
    raise NotImplementedError("B: boustrophedon decomposition")


def random_polygon(n_vertices: int, n_holes: int, seed: int) -> Polygon:
    """Đa giác ngẫu nhiên có lỗ; cùng seed phải cho cùng kết quả."""
    raise NotImplementedError("B: sinh đa giác ngẫu nhiên")
