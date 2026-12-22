import math
import random
import unittest

import shapely

from ccpp.cost import path_time
from ccpp.decompose import decompose, random_polygon
from ccpp.graph import build_instance, straight_line_transfer
from ccpp.solve_exact import solve_held_karp
from ccpp.sweep import min_width, sweep_patterns
from ccpp.types import Cell, Polygon

RECT = ((0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (0.0, 4.0))


def brute_width(hull):
    """Bề rộng nhỏ nhất: thử mọi cạnh của bao lồi, tính khoảng cách xa nhất tới cạnh đó."""
    n = len(hull)
    best = math.inf
    for i in range(n):
        a, b = hull[i], hull[(i + 1) % n]
        length = math.dist(a, b)
        dist = max(abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / length for p in hull)
        best = min(best, dist)
    return best


def sampled_width(points, samples=3600):
    best = math.inf
    for k in range(samples):
        th = math.pi * k / samples
        nx, ny = -math.sin(th), math.cos(th)
        proj = [x * nx + y * ny for x, y in points]
        best = min(best, max(proj) - min(proj))
    return best


def random_convex(rng, n):
    pts = [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(n)]
    return pts


class MinWidthTest(unittest.TestCase):
    def test_rectangle_width_and_edge_direction(self):
        width, angle = min_width(list(RECT))
        self.assertAlmostEqual(width, 4.0)  # khoảng cách giữa hai cạnh dài
        self.assertAlmostEqual(math.sin(angle), 0.0, places=9)  # cạnh dài nằm ngang

    def test_matches_brute_force(self):
        from ccpp.sweep import _hull

        rng = random.Random(0)
        for seed in range(200):
            pts = random_convex(rng, rng.randint(3, 12))
            hull = _hull(pts)
            if len(hull) < 3:
                continue
            with self.subTest(seed=seed):
                self.assertAlmostEqual(min_width(pts)[0], brute_width(hull), places=9)

    def test_agrees_with_dense_sampling(self):
        rng = random.Random(1)
        for seed in range(20):
            pts = random_convex(rng, 8)
            w = min_width(pts)[0]
            s = sampled_width(pts)
            with self.subTest(seed=seed):
                self.assertLessEqual(w, s + 1e-9)
                self.assertGreaterEqual(w, s - 1e-2 * max(1.0, s))

    def test_degenerate_input_rejected(self):
        with self.assertRaises(ValueError):
            min_width([(0.0, 0.0), (1.0, 1.0)])


class SweepPatternsTest(unittest.TestCase):
    def test_rectangle_lanes(self):
        patterns = sweep_patterns([Cell(7, RECT)], spacing=1.0)
        self.assertEqual(len(patterns), 4)
        self.assertTrue(all(p.cell_id == 7 for p in patterns))
        first = patterns[0]
        # 4 lượt quét ngang dài 10, mỗi lượt có hai đầu mút
        lanes = [(first.waypoints[i], first.waypoints[i + 1]) for i in range(0, len(first.waypoints), 2)]
        self.assertEqual(len(lanes), 4)
        for a, b in lanes:
            self.assertAlmostEqual(abs(a[0] - b[0]), 10.0)
            self.assertAlmostEqual(a[1], b[1])

    def test_cost_is_flight_time_and_waypoints_inside(self):
        rng = random.Random(3)
        cells = []
        for i in range(3):
            pts = random_convex(rng, 6)
            from ccpp.sweep import _hull

            cells.append(Cell(i, tuple(_hull(pts))))
        for p in sweep_patterns(cells, spacing=0.7):
            self.assertAlmostEqual(p.cost, path_time(p.waypoints))
            ring = cells[p.cell_id].boundary
            for x, y in p.waypoints:
                self.assertTrue(_inside_convex(ring, (x, y)), (x, y))

    def test_bad_spacing_rejected(self):
        with self.assertRaises(ValueError):
            sweep_patterns([Cell(0, RECT)], spacing=0.0)


class NonConvexCellTest(unittest.TestCase):
    def assert_inside(self, cells, patterns):
        regions = {c.id: shapely.Polygon(c.boundary).buffer(1e-6) for c in cells}
        for p in patterns:
            self.assertTrue(regions[p.cell_id].covers(shapely.LineString(p.waypoints)), (p.cell_id, p.angle))
        self.assertEqual({p.cell_id for p in patterns}, set(regions))

    def test_path_never_leaves_cell(self):
        for seed in range(40):
            cells = decompose(random_polygon(30, 3, seed))
            with self.subTest(seed=seed):
                self.assert_inside(cells, sweep_patterns(cells, spacing=4.0))

    def test_reflex_cell(self):
        # chữ V: đường nối thẳng giữa hai lượt đứng sẽ cắt ra ngoài đáy lõm
        cell = Cell(0, ((0.0, 0.0), (10.0, 8.0), (20.0, 0.0), (20.0, 4.0), (10.0, 12.0), (0.0, 4.0)))
        self.assert_inside([cell], sweep_patterns([cell], spacing=3.0))

    def test_pipeline_on_polygon_with_hole(self):
        hole = ((4.0, 3.0), (4.0, 7.0), (8.0, 7.0), (8.0, 3.0))
        polygon = Polygon(((0.0, 0.0), (12.0, 0.0), (12.0, 10.0), (0.0, 10.0)), (hole,))
        cells = decompose(polygon)
        patterns = sweep_patterns(cells, spacing=1.0)
        self.assert_inside(cells, patterns)
        solution = solve_held_karp(build_instance(patterns, straight_line_transfer(patterns)))
        self.assertEqual(sorted(patterns[i].cell_id for i in solution.tour), [c.id for c in cells])


def _inside_convex(ring, p, eps=1e-7):
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        if (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) < -eps:
            return False
    return True


if __name__ == "__main__":
    unittest.main()
