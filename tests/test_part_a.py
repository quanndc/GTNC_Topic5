import math
import random
import unittest

from ccpp.cost import tour_cost
from ccpp.fake import fake_instance
from ccpp.graph import build_instance, optimality_gap, straight_line_transfer
from ccpp.solve_exact import decode_atsp_tour, noon_bean, solve_brute_force, solve_held_karp
from ccpp.types import GTSPInstance, SweepPattern


def random_instance(sizes, seed):
    """Instance bất đối xứng, các pattern cùng ô không nằm liền nhau."""
    rng = random.Random(seed)
    cells = [cell for cell, size in enumerate(sizes) for _ in range(size)]
    rng.shuffle(cells)
    patterns = tuple(SweepPattern(c, ((0.0, 0.0), (1.0, 0.0)), 0.0, rng.uniform(0, 50)) for c in cells)
    transfer = tuple(
        tuple(math.inf if a == b else rng.uniform(0, 100) for b in cells) for a in cells
    )
    return GTSPInstance(patterns, transfer)


def as_atsp(matrix):
    """Ma trận ATSP viết thành GTSP mỗi cụm một đỉnh, để giải chính xác."""
    n = len(matrix)
    patterns = tuple(SweepPattern(i, ((0.0, 0.0),), 0.0, 0.0) for i in range(n))
    transfer = tuple(
        tuple(math.inf if i == j else matrix[i][j] for j in range(n)) for i in range(n)
    )
    return GTSPInstance(patterns, transfer)


class GraphTest(unittest.TestCase):
    def test_straight_line_transfer_goes_from_exit_to_entry(self):
        a = SweepPattern(0, ((0.0, 0.0), (3.0, 0.0)), 0.0, 1.0)
        b = SweepPattern(1, ((33.0, 0.0), (40.0, 0.0)), 0.0, 1.0)
        transfer = straight_line_transfer([a, b])
        self.assertAlmostEqual(transfer[0][1], 13.0)  # 30 m
        self.assertAlmostEqual(transfer[1][0], 3.0 + 40.0 / 3.0)  # 40 m
        self.assertTrue(math.isinf(transfer[0][0]))

    def test_build_instance(self):
        _, expected = fake_instance(3, seed=2)
        built = build_instance(list(expected.patterns), [list(r) for r in expected.transfer])
        self.assertEqual(built, expected)

    def test_build_instance_rejects_bad_matrix(self):
        _, ok = fake_instance(2, seed=0)
        rows = [list(r) for r in ok.transfer]
        with self.assertRaises(ValueError):
            build_instance(list(ok.patterns), rows[:-1])
        with self.assertRaises(ValueError):
            build_instance([], [])
        rows[0][-1] = -1.0
        with self.assertRaises(ValueError):
            build_instance(list(ok.patterns), rows)

    def test_optimality_gap(self):
        self.assertAlmostEqual(optimality_gap(110.0, 100.0), 0.10)


class ExactSolverTest(unittest.TestCase):
    def test_brute_force_on_hand_example(self):
        patterns = tuple(SweepPattern(c, ((0.0, 0.0),), 0.0, cost) for c, cost in ((0, 1.0), (0, 5.0), (1, 2.0)))
        inf = math.inf
        transfer = ((inf, inf, 10.0), (inf, inf, 1.0), (10.0, 1.0, inf))
        solution = solve_brute_force(GTSPInstance(patterns, transfer))
        self.assertEqual(sorted(solution.tour), [1, 2])  # đỉnh đắt hơn nhưng nối rẻ hơn
        self.assertAlmostEqual(solution.cost, 9.0)

    def test_held_karp_matches_brute_force(self):
        for seed in range(60):
            rng = random.Random(1000 + seed)
            sizes = [rng.randint(1, 4) for _ in range(rng.randint(1, 5))]
            instance = random_instance(sizes, seed)
            exact = solve_brute_force(instance)
            found = solve_held_karp(instance)
            with self.subTest(seed=seed, sizes=sizes):
                self.assertAlmostEqual(found.cost, exact.cost, places=7)
                self.assertAlmostEqual(tour_cost(instance, found.tour), found.cost, places=7)

    def test_held_karp_on_fake_data(self):
        _, instance = fake_instance(4, seed=3)
        self.assertAlmostEqual(solve_held_karp(instance).cost, solve_brute_force(instance).cost, places=7)

    def test_held_karp_rejects_too_many_cells(self):
        with self.assertRaises(ValueError):
            solve_held_karp(random_instance([1] * 17, 0))

    def test_empty_instance_rejected(self):
        for solver in (solve_brute_force, solve_held_karp):
            with self.assertRaises(ValueError):
                solver(GTSPInstance((), ()))


class NoonBeanTest(unittest.TestCase):
    def test_atsp_optimum_gives_gtsp_optimum(self):
        for seed in range(40):
            rng = random.Random(2000 + seed)
            sizes = [rng.randint(1, 3) for _ in range(rng.randint(2, 4))]
            instance = random_instance(sizes, seed)
            matrix, big_m = noon_bean(instance)
            atsp = solve_held_karp(as_atsp(matrix))
            tour = decode_atsp_tour(instance, atsp.tour)
            expected = solve_brute_force(instance).cost
            with self.subTest(seed=seed, sizes=sizes):
                self.assertAlmostEqual(atsp.cost - len(sizes) * big_m, expected, places=6)
                self.assertAlmostEqual(tour_cost(instance, tour), expected, places=6)

    def test_needs_two_cells(self):
        with self.assertRaises(ValueError):
            noon_bean(random_instance([3], 0))


if __name__ == "__main__":
    unittest.main()
