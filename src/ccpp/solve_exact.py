"""Phụ trách: A."""

from ccpp.types import GTSPInstance, Solution


def solve_held_karp(instance: GTSPInstance) -> Solution:
    """Held-Karp DP trên cụm, cho instance nhỏ (<= 12 ô)."""
    raise NotImplementedError("A: Held-Karp DP")


def noon_bean(instance: GTSPInstance) -> list[list[float]]:
    """Biến đổi Noon-Bean: GTSP -> ma trận ATSP."""
    raise NotImplementedError("A: Noon-Bean")
