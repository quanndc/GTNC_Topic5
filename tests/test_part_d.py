import itertools
import math
import random
import unittest

from ccpp.cost import path_time, tour_cost
from ccpp.fake import fake_instance
from ccpp.solve_exact import solve_brute_force, solve_held_karp
from ccpp.solve_heuristic import _cluster_optimize, _relocate, _two_opt, solve_gtsp, solve_gtsp_with_stats, solve_tsp_2opt
from ccpp.types import Polygon
from test_part_a import random_instance


def is_valid(instance, tour):
    return sorted(instance.patterns[v].cell_id for v in tour) == sorted(instance.clusters)


class HeuristicTest(unittest.TestCase):
    def test_tours_are_valid_and_cost_matches(self):
        for seed in range(30):
            rng = random.Random(3000 + seed)
            instance = random_instance([rng.randint(1, 4) for _ in range(rng.randint(1, 7))], seed)
            for solution in (solve_tsp_2opt(instance), solve_gtsp(instance, seed)):
                with self.subTest(seed=seed):
                    self.assertTrue(is_valid(instance, solution.tour))
                    self.assertAlmostEqual(tour_cost(instance, solution.tour), solution.cost, places=7)

    def test_never_below_optimum(self):
        for seed in range(20):
            instance = random_instance([3, 2, 4, 1, 3], seed)
            optimal = solve_brute_force(instance).cost
            with self.subTest(seed=seed):
                self.assertGreaterEqual(solve_tsp_2opt(instance).cost, optimal - 1e-7)
                self.assertGreaterEqual(solve_gtsp(instance, seed).cost, optimal - 1e-7)

    def test_gtsp_finds_optimum_on_small_fake_data(self):
        for seed in range(3):
            _, instance = fake_instance(6, seed=seed)
            self.assertAlmostEqual(solve_gtsp(instance, seed).cost, solve_held_karp(instance).cost, places=6)

    def test_gtsp_beats_or_ties_fixed_pattern_baseline(self):
        for seed in range(3):
            _, instance = fake_instance(8, seed=seed)
            self.assertLessEqual(solve_gtsp(instance, seed).cost, solve_tsp_2opt(instance).cost + 1e-7)

    def test_ablation_moves(self):
        _, instance = fake_instance(8, seed=1)
        optimal = solve_held_karp(instance).cost
        _, rounds = solve_gtsp_with_stats(instance, 0)
        self.assertGreaterEqual(rounds, 10)  # ít nhất một vòng mỗi lần khởi động lại
        for moves in ((), ("cluster",), ("2opt",), ("relocate",), ("cluster", "2opt")):
            with self.subTest(moves=moves):
                solution, _ = solve_gtsp_with_stats(instance, 0, moves=moves)
                self.assertTrue(is_valid(instance, solution.tour))
                self.assertGreaterEqual(solution.cost, optimal - 1e-7)
        with self.assertRaises(ValueError):
            solve_gtsp(instance, 0, moves=("2-opt",))

    def test_reproducible(self):
        _, instance = fake_instance(7, seed=4)
        self.assertEqual(solve_gtsp(instance, 5), solve_gtsp(instance, 5))


class MoveTest(unittest.TestCase):
    def test_cluster_optimize_matches_brute_force_for_fixed_order(self):
        for seed in range(30):
            instance = random_instance([2, 3, 1, 3], seed)
            clusters = instance.clusters
            order = list(clusters)
            random.Random(seed).shuffle(order)
            start = [clusters[c][0] for c in order]
            best = min(
                tour_cost(instance, list(choice))
                for choice in itertools.product(*(clusters[c] for c in order))
            )
            with self.subTest(seed=seed):
                self.assertAlmostEqual(tour_cost(instance, _cluster_optimize(instance, start)), best, places=7)

    def test_moves_only_improve(self):
        for seed in range(30):
            instance = random_instance([2, 2, 2, 2, 2, 2], seed)
            tour = [nodes[0] for nodes in instance.clusters.values()]
            for move in (_two_opt, _relocate):
                before = tour_cost(instance, tour)
                changed = move(instance, tour)
                after = tour_cost(instance, tour)
                with self.subTest(seed=seed, move=move.__name__):
                    self.assertTrue(is_valid(instance, tour))
                    self.assertLess(after, before) if changed else self.assertEqual(after, before)


class MetricsTest(unittest.TestCase):
    def setUp(self):
        try:
            from ccpp.metrics import count_turns, evaluate
        except ImportError:
            self.skipTest("cần shapely: uv sync")
        self.count_turns, self.evaluate = count_turns, evaluate

    def test_count_turns(self):
        self.assertEqual(self.count_turns([(0, 0), (1, 0), (2, 0)]), 0)  # thẳng hàng
        self.assertEqual(self.count_turns([(0, 0), (1, 0), (1, 0), (1, 1)]), 1)  # điểm trùng
        self.assertEqual(self.count_turns([(0, 0), (2, 0), (1, 0)]), 1)  # quay đầu

    def test_two_lane_zigzag_on_rectangle(self):
        rectangle = Polygon(((0, 0), (10, 0), (10, 4), (0, 4)))
        path = [(0, 1), (10, 1), (10, 3), (0, 3)]
        metrics = self.evaluate(rectangle, path, spacing=2.0, compute_time=0.5)
        self.assertAlmostEqual(metrics.coverage, 1.0, places=6)
        # đoạn nối dọc phủ lại dải 1 x 2 cộng hai phần tư hình tròn bán kính 1
        self.assertAlmostEqual(metrics.overlap, (2 + math.pi / 2) / 40, places=3)
        self.assertEqual((metrics.length, metrics.turns, metrics.compute_time), (22.0, 2, 0.5))
        self.assertAlmostEqual(metrics.flight_time, path_time(path))

    def test_hole_is_not_counted(self):
        with_hole = Polygon(((0, 0), (10, 0), (10, 4), (0, 4)), (((4, 2.5), (4, 3.5), (6, 3.5), (6, 2.5)),))
        one_lane = self.evaluate(with_hole, [(0, 1), (10, 1)], spacing=2.0, compute_time=0.0)
        self.assertAlmostEqual(one_lane.coverage, 20 / 38, places=6)


if __name__ == "__main__":
    unittest.main()
