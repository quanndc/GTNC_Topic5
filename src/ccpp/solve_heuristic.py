"""Heuristic cho E-GTSP. Phụ trách: D.

Tour là chu trình kín tour[0] -> tour[1] -> ... -> tour[-1] -> tour[0].
Chi phí = tổng cost của các pattern + tổng transfer, đúng bằng tour_cost.
Ma trận transfer KHÔNG đối xứng, nên mọi phép đảo đoạn đều tính cả chiều ngược.
"""

import random
from collections.abc import Sequence

from ccpp.cost import tour_cost
from ccpp.types import GTSPInstance, Solution

EPS = 1e-9  # chỉ nhận bước cải thiện thật, tránh lặp vô hạn do sai số số thực


def _nearest_neighbour(instance: GTSPInstance, start: int, candidates: Sequence[int]) -> list[int]:
    """Từ start, mỗi bước đi tới pattern rẻ nhất (transfer + cost) của một ô chưa thăm."""
    t, p = instance.transfer, instance.patterns
    tour, seen = [start], {p[start].cell_id}
    while len(seen) < len(instance.clusters):
        u = tour[-1]
        v = min((v for v in candidates if p[v].cell_id not in seen), key=lambda v: t[u][v] + p[v].cost)
        tour.append(v)
        seen.add(p[v].cell_id)
    return tour


def _two_opt(instance: GTSPInstance, tour: list[int]) -> bool:
    """Một lượt 2-opt (first improvement): đảo đoạn tour[i..j]. Trả về True nếu có cải thiện.

    Với i cố định, tăng dần j và cộng dồn chi phí đoạn theo chiều xuôi (fwd) và
    chiều ngược (rev), nên mỗi bước thử là O(1), cả lượt O(m^2).
    """
    t, m = instance.transfer, len(tour)
    for i in range(m - 1):
        fwd = rev = 0.0
        for j in range(i + 1, min(m, i + m - 1)):  # đoạn dài m thì đảo cả chu trình, vô nghĩa
            fwd += t[tour[j - 1]][tour[j]]
            rev += t[tour[j]][tour[j - 1]]
            a, x, y, b = tour[i - 1], tour[i], tour[j], tour[(j + 1) % m]
            delta = (t[a][y] + rev + t[x][b]) - (t[a][x] + fwd + t[y][b])
            if delta < -EPS:
                tour[i : j + 1] = tour[i : j + 1][::-1]
                return True
    return False


def _relocate(instance: GTSPInstance, tour: list[int]) -> bool:
    """Lấy một ô ra, chèn lại vào vị trí tốt nhất VỚI pattern tốt nhất của ô đó.

    Đổi được cả thứ tự lẫn hướng quét. Mỗi ô O(m k), cả lượt O(m^2 k).
    """
    t, p, m = instance.transfer, instance.patterns, len(tour)
    if m < 3:
        return False
    clusters = instance.clusters
    for i in range(m):
        v = tour[i]
        a, b = tour[i - 1], tour[(i + 1) % m]
        saved = t[a][v] + p[v].cost + t[v][b] - t[a][b]
        rest = tour[:i] + tour[i + 1 :]
        best = (saved - EPS, None, None)
        for u in clusters[p[v].cell_id]:
            for k in range(len(rest)):
                c, d = rest[k - 1], rest[k]
                added = t[c][u] + p[u].cost + t[u][d] - t[c][d]
                if added < best[0]:
                    best = (added, k, u)
        if best[1] is not None:
            _, k, u = best
            tour[:] = rest[:k] + [u] + rest[k:]
            return True
    return False


def _cluster_optimize(instance: GTSPInstance, tour: list[int]) -> list[int]:
    """Giữ nguyên thứ tự ô, chọn lại pattern tối ưu cho từng ô bằng quy hoạch động.

    Thứ tự ô cố định thì bài toán là đường ngắn nhất trên đồ thị nhiều tầng
    (tầng = ô). Thử mọi đỉnh của ô đầu: O(m k^3). Không bao giờ làm tour tệ đi.
    """
    t, p, clusters = instance.transfer, instance.patterns, instance.clusters
    m = len(tour)
    if m < 2:
        return [min(clusters[p[tour[0]].cell_id], key=lambda v: p[v].cost)]
    # Xoay để ô ít pattern nhất đứng đầu: ít điểm xuất phát phải thử nhất.
    layers = [clusters[p[v].cell_id] for v in tour]
    shift = min(range(m), key=lambda k: len(layers[k]))
    layers = layers[shift:] + layers[:shift]

    best_cost, best_tour = tour_cost(instance, tour), tour
    for s in layers[0]:
        dist, parent = {s: p[s].cost}, []
        for layer in layers[1:]:
            back = {v: min(dist, key=lambda u: dist[u] + t[u][v]) for v in layer}
            dist = {v: dist[back[v]] + t[back[v]][v] + p[v].cost for v in layer}
            parent.append(back)
        end = min(dist, key=lambda v: dist[v] + t[v][s])
        cost = dist[end] + t[end][s]
        if cost < best_cost - EPS:
            path = [end]
            for back in reversed(parent):
                path.append(back[path[-1]])
            best_cost, best_tour = cost, path[::-1]
    return list(best_tour)


def solve_tsp_2opt(instance: GTSPInstance) -> Solution:
    """Baseline: mỗi ô cố định một pattern (một hướng), nearest-neighbour + 2-opt.

    Pattern cố định = pattern có cost trong ô nhỏ nhất (tie: chỉ số nhỏ nhất),
    tức là chọn hướng quét theo từng ô riêng lẻ, không xét đường nối giữa các ô.
    """
    p = instance.patterns
    if not p:
        raise ValueError("instance rỗng")
    fixed = [min(nodes, key=lambda v: p[v].cost) for nodes in instance.clusters.values()]
    tour = _nearest_neighbour(instance, fixed[0], fixed)
    while _two_opt(instance, tour):
        pass
    return Solution(tuple(tour), tour_cost(instance, tour))


MOVES = ("cluster", "2opt", "relocate")  # chọn lại pattern, 2-opt, relocate


def local_search(
    instance: GTSPInstance, tour: list[int], moves: Sequence[str] = MOVES
) -> tuple[list[int], int]:
    """Lặp các phép trong `moves` đến khi không phép nào cải thiện.

    Trả về (tour, số vòng lặp). Mỗi vòng = một lần chọn lại pattern + tối đa một bước
    2-opt hoặc relocate; số vòng không phụ thuộc ngôn ngữ cài đặt.
    """
    if unknown := set(moves) - set(MOVES):
        raise ValueError(f"phép không hợp lệ: {sorted(unknown)}")
    rounds = 0
    while True:
        rounds += 1
        if "cluster" in moves:
            tour = _cluster_optimize(instance, tour)
        if not (
            ("2opt" in moves and _two_opt(instance, tour))
            or ("relocate" in moves and _relocate(instance, tour))
        ):
            return tour, rounds


def solve_gtsp_with_stats(
    instance: GTSPInstance, seed: int, restarts: int = 10, moves: Sequence[str] = MOVES
) -> tuple[Solution, int]:
    """Như solve_gtsp, trả thêm tổng số vòng local search của mọi lần khởi động lại."""
    p = instance.patterns
    if not p:
        raise ValueError("instance rỗng")
    rng = random.Random(seed)
    everything = range(len(p))
    best, total_rounds = None, 0
    for _ in range(restarts):
        start = _nearest_neighbour(instance, rng.randrange(len(p)), everything)
        tour, rounds = local_search(instance, start, moves)
        total_rounds += rounds
        cost = tour_cost(instance, tour)
        if best is None or cost < best.cost:
            best = Solution(tuple(tour), cost)
    return best, total_rounds


def solve_gtsp(
    instance: GTSPInstance, seed: int, restarts: int = 10, moves: Sequence[str] = MOVES
) -> Solution:
    """GTSP có chọn hướng quét: greedy (nearest-neighbour trên mọi pattern) + local search.

    Chạy lại từ `restarts` pattern xuất phát ngẫu nhiên (theo seed), lấy tour tốt nhất.
    `moves` chọn các phép local search được dùng (để ablation).
    """
    return solve_gtsp_with_stats(instance, seed, restarts, moves)[0]
