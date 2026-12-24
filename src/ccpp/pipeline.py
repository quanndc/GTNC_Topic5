"""Ghép đường quét trong ô và đường nối thành một đường bay hoàn chỉnh."""

from ccpp.sweep import VisibilityGraph
from ccpp.types import GTSPInstance, Point, Polygon, Solution


def assemble_path(polygon: Polygon, instance: GTSPInstance, solution: Solution) -> list[Point]:
    """Đường gấp khúc kín theo tour; path_time của nó đúng bằng solution.cost.

    Chỉ có một ô thì không quay về điểm đầu, giống tour_cost.
    """
    chosen = [instance.patterns[i] for i in solution.tour]
    path = list(chosen[0].waypoints)
    if len(chosen) == 1:
        return path
    graph = VisibilityGraph(polygon)
    for pattern in [*chosen[1:], chosen[0]]:
        connection = graph.path(path[-1], pattern.entry)
        path.extend(connection[1:-1])
        path.extend(pattern.waypoints if pattern is not chosen[0] else [pattern.entry])
    return path
