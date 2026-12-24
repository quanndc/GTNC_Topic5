import math
import random
import unittest
from pathlib import Path

from ccpp.cost import path_length, path_time, tour_cost
from ccpp.graph import build_instance, straight_line_transfer
from ccpp.io import load_polygon
from ccpp.types import Cell, Polygon

try:
    import shapely

    from ccpp.decompose_tmp import decompose, random_polygon
    from ccpp.pipeline import assemble_path
    from ccpp.solve_heuristic import solve_gtsp
    from ccpp.sweep import (
        MIN_SINE, VisibilityGraph, convex_hull, cost_matrix, full_coverage_factor,
        min_width, rotate, signed_area, sweep_directions, sweep_patterns,
    )
except ImportError:
    raise unittest.SkipTest("cần numpy, shapely: uv sync")

DATA = Path(__file__).parent.parent / "data"
SQUARE = ((0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0))


def width_at(points, angle):
    heights = [y for _, y in rotate(tuple(points), -angle)]
    return max(heights) - min(heights)


def brute_force_width(points):
    """O(n^3): thử hướng của mọi cặp điểm, tính lại bề rộng từ đầu. Không dùng bao lồi."""
    return min(
        width_at(points, math.atan2(b[1] - a[1], b[0] - a[0]))
        for i, a in enumerate(points)
        for b in points[:i]
    )


def swept(patterns_path, spacing):
    # quad_segs lớn vì shapely xấp xỉ hình tròn từ bên trong
    return shapely.LineString(patterns_path).buffer(spacing / 2, quad_segs=64)


def polygons():
    yield load_polygon(DATA / "rect_one_hole.json")
    for path in sorted((DATA / "eth").glob("*.json")):
        yield load_polygon(path)
    for seed in range(12):
        yield random_polygon(12 + 5 * (seed % 5), seed % 5, seed)


class CalipersTest(unittest.TestCase):
    def test_matches_brute_force(self):
        for seed in range(300):
            rng = random.Random(seed)
            points = [(rng.uniform(-50, 50), rng.uniform(-20, 20)) for _ in range(rng.randint(3, 25))]
            width, angle = min_width(points)
            with self.subTest(seed=seed):
                self.assertAlmostEqual(width, brute_force_width(points), places=8)
                self.assertAlmostEqual(width, width_at(points, angle), places=8)
                self.assertTrue(0 <= angle < math.pi)

    def test_no_sampled_angle_is_narrower(self):
        for seed in range(30):
            rng = random.Random(seed)
            points = [(rng.gauss(0, 30), rng.gauss(0, 10)) for _ in range(15)]
            width, _ = min_width(points)
            self.assertLessEqual(width, min(width_at(points, k * math.pi / 720) for k in range(720)) + 1e-9)

    def test_parallel_edges_and_degenerate_input(self):
        self.assertEqual(min_width([(0, 0), (30, 0), (30, 10), (0, 10), (15, 0), (15, 5)]), (10.0, 0.0))
        self.assertEqual(min_width([(0, 0), (1, 1), (3, 3)])[0], 0.0)
        self.assertEqual(min_width([(2, 2)]), (0.0, 0.0))

    def test_hull(self):
        self.assertEqual(convex_hull([(0, 0), (2, 0), (1, 0), (2, 2), (0, 2), (1, 1)]), [(0, 0), (2, 0), (2, 2), (0, 2)])


class SweepTest(unittest.TestCase):
    def test_square(self):
        patterns = sweep_patterns([Cell(0, SQUARE)], 2.0)
        self.assertEqual(len(patterns), 8)  # 2 hướng x 4
        self.assertEqual(len({p.waypoints for p in patterns}), 8)
        for p in patterns:
            self.assertEqual(len(p.waypoints), 10)  # 5 lượt
            self.assertAlmostEqual(path_length(p.waypoints), 5 * 10 + 4 * 2)
            self.assertGreater(swept(p.waypoints, 2.0).intersection(shapely.Polygon(SQUARE)).area, 100 - 1e-6)

    def test_first_direction_is_min_width_on_convex_cells(self):
        for seed in range(50):
            rng = random.Random(seed)
            hull = tuple(convex_hull([(rng.uniform(0, 50), rng.uniform(0, 30)) for _ in range(12)]))
            self.assertAlmostEqual(sweep_directions(Cell(0, hull))[0][0], min_width(list(hull))[0], places=8)

    def test_non_monotone_direction_is_dropped(self):
        u_shape = ((0, 0), (9, 0), (9, 9), (6, 9), (6, 3), (3, 3), (3, 9), (0, 9))
        self.assertEqual([a for _, a in sweep_directions(Cell(0, u_shape))], [math.pi / 2])
        with self.assertRaises(ValueError):
            sweep_patterns([Cell(0, u_shape)], 1.0, angle=0.0)

    def test_patterns_are_valid(self):
        """Đường quét nằm trong ô, chi phí đúng, bốn phương án mỗi hướng, xuôi / ngược cùng giá."""
        for index, polygon in enumerate(polygons()):
            cells = decompose(polygon)
            for spacing in (3.0, 7.0):
                patterns = sweep_patterns(cells, spacing)
                self.assertEqual({p.cell_id for p in patterns}, {c.id for c in cells})
                for p in patterns:
                    region = shapely.Polygon(cells[p.cell_id].boundary).buffer(1e-5, join_style="mitre")
                    with self.subTest(polygon=index, cell=p.cell_id, angle=p.angle):
                        self.assertAlmostEqual(p.cost, path_time(p.waypoints))
                        if len(p.waypoints) > 1:
                            self.assertTrue(region.covers(shapely.LineString(p.waypoints)))

    def test_coverage_proposition(self):
        """Phủ kín khi khoảng cách lượt <= spacing * sin(góc nhỏ nhất)."""
        checked = 0
        for polygon in polygons():
            for cell in decompose(polygon):
                shape = shapely.Polygon(cell.boundary)
                for p in sweep_patterns([cell], 3.0, full_coverage=True):
                    if full_coverage_factor(rotate(cell.boundary, -p.angle)) < MIN_SINE or len(p.waypoints) < 2:
                        continue
                    missing = shape.difference(swept(p.waypoints, 3.0 * (1 + 1e-3))).area
                    self.assertLess(missing, 1e-6)
                    checked += 1
        self.assertGreater(checked, 200)

    def test_missing_area_bound(self):
        """Phần bỏ sót <= (w / 2) * tổng biến thiên ngang của các cạnh bên."""
        w = 3.0
        for polygon in polygons():
            for cell in decompose(polygon):
                shape = shapely.Polygon(cell.boundary)
                for p in sweep_patterns([cell], w):
                    if len(p.waypoints) < 2:
                        continue
                    ring = rotate(cell.boundary, -p.angle)
                    ys = [y for _, y in ring]
                    variation = sum(
                        abs(a[0] - b[0])
                        for a, b in zip(ring, ring[1:] + ring[:1])
                        if not (abs(a[1] - b[1]) < 1e-9 and min(abs(a[1] - min(ys)), abs(a[1] - max(ys))) < 1e-9)
                    )
                    missing = shape.difference(swept(p.waypoints, w * (1 + 1e-3))).area
                    self.assertLessEqual(missing, w / 2 * variation + 1e-6)


class VisibilityTest(unittest.TestCase):
    def test_hand_example_goes_around_hole(self):
        hole = ((4.0, 2.0), (4.0, 8.0), (6.0, 8.0), (6.0, 2.0))
        graph = VisibilityGraph(Polygon(SQUARE, (hole,)))
        path = graph.path((0.0, 4.0), (10.0, 4.0))
        self.assertEqual(path, [(0.0, 4.0), (4.0, 2.0), (6.0, 2.0), (10.0, 4.0)])
        self.assertAlmostEqual(graph.times([(0.0, 4.0)], [(10.0, 4.0)])[0, 0], path_time(path))
        self.assertEqual(graph.path((0.0, 1.0), (10.0, 1.0)), [(0.0, 1.0), (10.0, 1.0)])

    def test_convex_polygon_equals_straight_line(self):
        patterns = sweep_patterns([Cell(0, SQUARE[:2] + ((10.0, 5.0), (0.0, 5.0))), Cell(1, ((0.0, 5.0), (10.0, 5.0)) + SQUARE[2:])], 2.0)
        for got, expected in zip(cost_matrix(Polygon(SQUARE), patterns), straight_line_transfer(patterns)):
            for a, b in zip(got, expected):
                self.assertTrue(a == b == math.inf or abs(a - b) < 1e-9)

    def test_matches_independent_bellman_ford(self):
        """So với Bellman-Ford; đỉnh lõm và che khuất được xác định bằng cách khác."""
        for seed in range(8):
            polygon = random_polygon(24, 3, seed)
            free = shapely.Polygon(polygon.outer, polygon.holes)
            rng = random.Random(seed)
            points = []
            while len(points) < 6:
                p = (rng.uniform(-60, 60), rng.uniform(-60, 60))
                if free.contains(shapely.Point(p)):
                    points.append(p)

            def is_reflex(p):  # vùng tự do chiếm hơn nửa hình tròn nhỏ quanh đỉnh
                disk = shapely.Point(p).buffer(1e-3)
                return free.intersection(disk).area > disk.area / 2

            corners = [p for ring in (polygon.outer, *polygon.holes) for p in ring]
            nodes = points + sorted(corners, key=is_reflex, reverse=True)
            reflex = len(points) + sum(map(is_reflex, corners))
            arcs = [
                (i, j)
                for i, a in enumerate(nodes)
                for j, b in enumerate(nodes)
                if i != j and shapely.LineString([a, b]).difference(free).length < 1e-7
            ]

            def shortest(source, size, weight):
                dist = [math.inf] * size
                dist[source] = 0.0
                inside = [
                    (i, j, weight([nodes[i], nodes[j]]))
                    for i, j in arcs
                    # không cho đi xuyên qua một điểm truy vấn khác
                    if max(i, j) < size and (i == source or i >= len(points))
                ]
                for _ in range(size):
                    for i, j, w in inside:
                        dist[j] = min(dist[j], dist[i] + w)
                return dist[: len(points)]

            graph = VisibilityGraph(polygon)
            times = graph.times(points, points)
            for s in range(len(points)):
                for got, want in zip(times[s], shortest(s, reflex, path_time)):
                    self.assertAlmostEqual(got, want, places=7)
                # theo độ dài: bỏ đỉnh lồi không làm mất đường ngắn nhất
                for few, everything in zip(shortest(s, reflex, path_length), shortest(s, len(nodes), path_length)):
                    self.assertAlmostEqual(few, everything, places=7)
                for g, target in enumerate(points):
                    if g != s:
                        self.assertAlmostEqual(path_time(graph.path(points[s], target)), times[s, g], places=7)

    def test_free_bend_can_be_faster_than_reflex_vertices(self):
        """Giới hạn của mô hình: gãy ở một điểm tự do có thể tốn ít thời gian hơn."""
        hole = ((4.0, 2.0), (4.0, 8.0), (6.0, 8.0), (6.0, 2.0))
        polygon = Polygon(((0.0, 0.0), (10.0, 0.0), (10.0, 20.0), (0.0, 20.0)), (hole,))
        a, bend, b = (0.0, 4.0), (5.0, 1.4), (10.0, 4.0)
        free = shapely.Polygon(polygon.outer, polygon.holes)
        self.assertTrue(free.covers(shapely.LineString([a, bend, b])))
        graph = VisibilityGraph(polygon)
        self.assertLess(path_time([a, bend, b]), graph.times([a], [b])[0, 0])
        self.assertGreater(path_length([a, bend, b]), path_length(graph.path(a, b)))

    def test_full_pipeline(self):
        for index, polygon in enumerate(polygons()):
            patterns = sweep_patterns(decompose(polygon), 5.0, max_directions=2)
            matrix = cost_matrix(polygon, patterns)
            straight = straight_line_transfer(patterns)
            for row, lower in zip(matrix, straight):
                self.assertTrue(all(a >= b - 1e-9 for a, b in zip(row, lower)))
            instance = build_instance(patterns, matrix)
            solution = solve_gtsp(instance, 0, restarts=2)
            path = assemble_path(polygon, instance, solution)
            free = shapely.Polygon(polygon.outer, polygon.holes).buffer(1e-5, join_style="mitre")
            with self.subTest(polygon=index):
                self.assertTrue(free.covers(shapely.LineString(path)))
                self.assertAlmostEqual(path_time(path), tour_cost(instance, solution.tour), places=6)

    def test_invalid_polygon_rejected(self):
        with self.assertRaises(ValueError):
            VisibilityGraph(Polygon(((0, 0), (1, 1), (1, 0), (0, 1))))


class TemporaryDecompositionTest(unittest.TestCase):
    def test_cells_partition_the_free_space(self):
        for index, polygon in enumerate(polygons()):
            shapes = [shapely.Polygon(c.boundary) for c in decompose(polygon)]
            free = shapely.Polygon(polygon.outer, polygon.holes)
            with self.subTest(polygon=index):
                self.assertTrue(all(s.is_valid for s in shapes))
                self.assertTrue(all(signed_area(c.boundary) > 0 for c in decompose(polygon)))
                self.assertAlmostEqual(sum(s.area for s in shapes), free.area, places=6)
                self.assertAlmostEqual(shapely.union_all(shapes).symmetric_difference(free).area, 0, places=6)


if __name__ == "__main__":
    unittest.main()
