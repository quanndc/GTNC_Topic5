"""Phụ trách: D."""

from ccpp.types import GTSPInstance, Solution


def solve_tsp_2opt(instance: GTSPInstance) -> Solution:
    """Baseline: mỗi ô cố định một pattern (một hướng), nearest-neighbour + 2-opt.

    Lưu ý: ma trận không đối xứng, đảo đoạn trong 2-opt phải tính lại chi phí.
    """
    raise NotImplementedError("D: TSP baseline")


def solve_gtsp(instance: GTSPInstance, seed: int) -> Solution:
    """GTSP có chọn hướng quét: greedy + local search."""
    raise NotImplementedError("D: GTSP heuristic")
