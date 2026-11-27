"""Lời giải chính xác và biến đổi Noon-Bean. Phụ trách: A.

Chi phí cung u -> v là transfer[u][v] + cost của v, nên tổng chu trình
đúng bằng tour_cost.
"""

import itertools
import math
from collections.abc import Sequence
from operator import add

from ccpp.cost import tour_cost
from ccpp.types import GTSPInstance, Solution

MAX_CELLS = 16  # thời gian và bộ nhớ tăng theo 2^m


def _arc_weights(instance: GTSPInstance) -> list[list[float]]:
    costs = [p.cost for p in instance.patterns]
    return [[value + costs[v] for v, value in enumerate(row)] for row in instance.transfer]


def _clusters(instance: GTSPInstance) -> list[list[int]]:
    """Danh sách cụm, cụm nhỏ nhất đứng đầu (làm gốc để ít phải thử nhất)."""
    clusters = sorted(instance.clusters.values(), key=len)
    if not clusters:
        raise ValueError("instance rỗng")
    return clusters


def _solution(instance: GTSPInstance, tour: Sequence[int]) -> Solution:
    return Solution(tuple(tour), tour_cost(instance, tour))


def solve_brute_force(instance: GTSPInstance) -> Solution:
    """Thử mọi thứ tự ô và mọi lựa chọn pattern. Chỉ để kiểm thử (<= 6 ô)."""
    root, *others = _clusters(instance)
    tours = (
        tour
        for order in itertools.permutations(others)
        for tour in itertools.product(root, *order)
    )
    return _solution(instance, min(tours, key=lambda t: tour_cost(instance, t)))


def solve_held_karp(instance: GTSPInstance) -> Solution:
    """Held-Karp DP trên tập cụm.

    dp[S][j][v]: đường rẻ nhất từ đỉnh gốc s, đi qua đúng tập cụm S,
    kết thúc ở đỉnh v của cụm j. Với m cụm, mỗi cụm k đỉnh:
    thời gian O(2^m m^2 k^3), bộ nhớ O(2^m m k).
    """
    root, *others = _clusters(instance)
    r = len(others)
    if r + 1 > MAX_CELLS:
        raise ValueError(f"Held-Karp chỉ dùng cho <= {MAX_CELLS} ô")
    if r == 0:
        return _solution(instance, [min(root, key=lambda v: instance.patterns[v].cost)])

    w = _arc_weights(instance)
    # into[j][t][b]: chi phí từ mọi đỉnh của cụm j đến đỉnh thứ b của cụm t
    into = [[[[w[u][v] for u in cj] for v in ct] for ct in others] for cj in others]
    full = (1 << r) - 1

    best_cost, best_tour = math.inf, None
    for s in root:
        dp: list[list] = [[None] * r for _ in range(full + 1)]
        for j, cluster in enumerate(others):
            dp[1 << j][j] = [w[s][v] for v in cluster]
        for mask in range(1, full):
            ends = [j for j in range(r) if mask >> j & 1]
            for t in range(r):
                if mask >> t & 1:
                    continue
                dp[mask | 1 << t][t] = [
                    min(min(map(add, dp[mask][j], into[j][t][b])) for j in ends)
                    for b in range(len(others[t]))
                ]

        cost, j, a = min(
            (dp[full][j][a] + w[u][s], j, a)
            for j in range(r)
            for a, u in enumerate(others[j])
        )
        if cost >= best_cost:
            continue

        # Truy vết ngược, không cần lưu bảng cha.
        tour, mask = [others[j][a]], full
        while mask != 1 << j:
            previous = mask ^ (1 << j)
            _, i, c = min(
                (dp[previous][i][c] + w[u][tour[-1]], i, c)
                for i in range(r)
                if previous >> i & 1
                for c, u in enumerate(others[i])
            )
            mask, j = previous, i
            tour.append(others[i][c])
        best_cost, best_tour = cost, [s, *reversed(tour)]

    return _solution(instance, best_tour)


def noon_bean(instance: GTSPInstance) -> tuple[list[list[float]], float]:
    """Biến đổi Noon-Bean: trả về (ma trận ATSP, M).

    Chi phí GTSP tối ưu = chi phí ATSP tối ưu - m * M, với m là số ô.
    """
    clusters = list(instance.clusters.values())
    if len(clusters) < 2:
        raise ValueError("Noon-Bean cần ít nhất 2 ô")
    w = _arc_weights(instance)
    n = len(instance.patterns)
    cell = [p.cell_id for p in instance.patterns]
    # M lớn hơn chi phí của mọi tour GTSP
    big_m = 1.0 + sum(max(w[u][v] for v in range(n) if cell[u] != cell[v]) for u in range(n))

    matrix = [[math.inf] * n for _ in range(n)]
    for cluster in clusters:
        for i, u in enumerate(cluster):
            previous = cluster[i - 1]
            if previous != u:
                matrix[previous][u] = 0.0  # vòng 0 chi phí trong cụm
            for v in range(n):
                if cell[v] != cell[u]:
                    matrix[previous][v] = w[u][v] + big_m
    return matrix, big_m


def decode_atsp_tour(instance: GTSPInstance, atsp_tour: Sequence[int]) -> tuple[int, ...]:
    """Tour ATSP -> tour GTSP: lấy đỉnh đầu tiên đi vào mỗi cụm."""
    cell = [p.cell_id for p in instance.patterns]
    entries = tuple(
        node for i, node in enumerate(atsp_tour) if cell[atsp_tour[i - 1]] != cell[node]
    )
    if len(entries) != len(instance.clusters):
        raise ValueError("tour ATSP không đi liền mạch từng cụm")
    return entries
