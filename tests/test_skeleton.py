import math
import unittest
from pathlib import Path

from ccpp.cost import path_length, segment_time, tour_cost
from ccpp.fake import fake_instance
from ccpp.io import load_polygon

DATA = Path(__file__).parent.parent / "data"


def signed_area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


class CostTest(unittest.TestCase):
    def test_path_length(self):
        self.assertEqual(path_length([(0, 0), (3, 4), (3, 10)]), 11)

    def test_segment_time(self):
        self.assertAlmostEqual(segment_time(4, v_max=3, a_max=1), 4.0)  # chưa đạt v_max
        self.assertAlmostEqual(segment_time(9, v_max=3, a_max=1), 6.0)  # ranh giới
        self.assertAlmostEqual(segment_time(30, v_max=3, a_max=1), 13.0)


class FakeInstanceTest(unittest.TestCase):
    def setUp(self):
        self.cells, self.instance = fake_instance(5, seed=1)

    def test_shape(self):
        n = len(self.instance.patterns)
        self.assertEqual(n, 40)
        self.assertEqual(len(self.instance.clusters), 5)
        self.assertTrue(all(len(row) == n for row in self.instance.transfer))
        for i, a in enumerate(self.instance.patterns):
            for j, b in enumerate(self.instance.patterns):
                self.assertEqual(math.isinf(self.instance.transfer[i][j]), a.cell_id == b.cell_id)

    def test_reproducible(self):
        self.assertEqual(fake_instance(5, seed=1), (self.cells, self.instance))

    def test_waypoints_inside_cell(self):
        for p in self.instance.patterns:
            (x0, y0), _, (x1, y1), _ = self.cells[p.cell_id].boundary
            for x, y in p.waypoints:
                self.assertTrue(x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9)

    def test_eight_distinct_patterns_per_cell(self):
        for indices in self.instance.clusters.values():
            self.assertEqual(len({self.instance.patterns[i].waypoints for i in indices}), 8)

    def test_tour_cost(self):
        tour = [indices[0] for indices in self.instance.clusters.values()]
        self.assertTrue(math.isfinite(tour_cost(self.instance, tour)))
        with self.assertRaises(ValueError):
            tour_cost(self.instance, tour[:-1])


class DataTest(unittest.TestCase):
    def test_example_polygon_orientation(self):
        polygon = load_polygon(DATA / "rect_one_hole.json")
        self.assertGreater(signed_area(polygon.outer), 0)
        self.assertTrue(all(signed_area(h) < 0 for h in polygon.holes))


if __name__ == "__main__":
    unittest.main()
