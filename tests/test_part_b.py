import math
import random
import unittest
from pathlib import Path

import shapely

from ccpp.decompose import decompose, random_polygon
from ccpp.io import load_polygon
from ccpp.types import Polygon

DATA = Path(__file__).parent.parent / "data"


def box(x0, y0, x1, y1, hole=False):
    ring = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    return ring[::-1] if hole else ring


def diamond(cx, cy, r):
    return ((cx - r, cy), (cx, cy + r), (cx + r, cy), (cx, cy - r))  # CW


class DecomposeTest(unittest.TestCase):
    def check(self, polygon):
        """Ô đơn, CCW, đơn điệu theo x, không chồng nhau, hợp đúng bằng vùng tự do."""
        cells = decompose(polygon)
        region = shapely.Polygon(polygon.outer, polygon.holes)
        self.assertTrue(region.is_valid, "bản thân test dựng đa giác sai")
        shapes = [shapely.Polygon(c.boundary) for c in cells]
        for cell, shape in zip(cells, shapes):
            self.assertTrue(shape.is_valid, cell.boundary)
            self.assertTrue(shape.exterior.is_ccw, cell.boundary)
            xs = [p[0] for p in cell.boundary]
            steps = [b - a for a, b in zip(xs, xs[1:] + xs[:1]) if a != b]
            turns = sum((a > 0) != (b > 0) for a, b in zip(steps, steps[1:] + steps[:1]))
            self.assertEqual(turns, 2, cell.boundary)
        union = shapely.union_all(shapes)
        self.assertAlmostEqual(sum(s.area for s in shapes), region.area, delta=1e-6 * region.area)
        self.assertLess(union.symmetric_difference(region).area, 1e-6 * region.area)
        self.assertEqual([c.id for c in cells], list(range(len(cells))))
        return cells

    def test_no_hole_rectangle_is_one_cell(self):
        cells = self.check(Polygon(box(0, 0, 10, 5)))
        self.assertEqual(len(cells), 1)
        self.assertEqual(len(cells[0].boundary), 4)

    def test_example_file(self):
        self.assertEqual(len(self.check(load_polygon(DATA / "rect_one_hole.json"))), 4)

    def test_holes_in_general_position_give_3h_plus_1_cells(self):
        holes = tuple(diamond(10 * i + 5, 10 + 0.37 * i, 2) for i in range(6))
        self.assertEqual(len(self.check(Polygon(box(0, 0, 70, 30), holes))), 19)

    def test_holes_stacked_at_same_x(self):
        holes = tuple(box(4, y, 6, y + 2, hole=True) for y in (2, 6, 10))
        # trái, phải, và 4 khoảng giữa các lỗ
        self.assertEqual(len(self.check(Polygon(box(0, 0, 10, 14), holes))), 6)

    def test_hole_right_side_aligned_with_next_left_side(self):
        holes = (box(2, 2, 4, 4, hole=True), box(4, 6, 6, 8, hole=True))
        self.check(Polygon(box(0, 0, 10, 10), holes))

    def test_steps_and_vertical_edges(self):
        outer = ((0, 0), (4, 0), (4, 2), (8, 2), (8, 1), (12, 1), (12, 9), (8, 9), (8, 7), (4, 7), (4, 10), (0, 10))
        self.assertEqual(len(self.check(Polygon(outer))), 1)

    def test_outer_opens_and_closes(self):
        # hình chữ U nằm ngang: khoảng rỗng mở về bên phải
        u = ((0, 0), (10, 0), (10, 3), (3, 3), (3, 6), (10, 6), (10, 9), (0, 9))
        self.assertEqual(len(self.check(Polygon(u))), 3)
        self.assertEqual(len(self.check(Polygon(tuple((10 - x, y) for x, y in u[::-1])))), 3)

    def test_collinear_and_repeated_x_vertices(self):
        outer = ((0, 0), (5, 0), (10, 0), (10, 5), (10, 10), (5, 10), (0, 10), (0, 5))
        hole = ((3, 3), (3, 5), (3, 7), (5, 7), (7, 7), (7, 3), (5, 3))  # CW
        self.assertEqual(len(self.check(Polygon(outer, (hole,)))), 4)

    def test_random_grid_holes(self):
        """Lỗ vuông / thoi trên lưới nguyên: rất nhiều đỉnh trùng x và trùng y."""
        rng = random.Random(0)
        for trial in range(60):
            holes = []
            for i in range(5):
                for j in range(5):
                    x, y = 10 * i + 2, 10 * j + 2
                    kind = rng.randrange(4)
                    if kind == 1:
                        holes.append(box(x, y, x + 2 * rng.randint(1, 3), y + 2 * rng.randint(1, 3), hole=True))
                    elif kind == 2:
                        holes.append(diamond(x + 3, y + 3, rng.randint(1, 3)))
            with self.subTest(trial=trial):
                self.check(Polygon(box(0, 0, 50, 50), tuple(holes)))

    def test_random_polygons(self):
        for seed in range(150):
            rng = random.Random(seed)
            holes = rng.randint(0, 6)
            n = rng.randint(3 * holes + 8, 90)
            with self.subTest(seed=seed):
                polygon = random_polygon(n, holes, seed)
                cells = self.check(polygon)
                self.assertLessEqual(len(cells), 3 * n // 2)
                # quay đa giác đổi hướng quét; diện tích vẫn phải khớp
                c, s = math.cos(seed), math.sin(seed)
                turn = lambda ring: tuple((c * x - s * y, s * x + c * y) for x, y in ring)
                self.check(Polygon(turn(polygon.outer), tuple(turn(h) for h in polygon.holes)))

    def test_invalid_input_rejected(self):
        with self.assertRaises(ValueError):
            decompose(Polygon(((0, 0), (0, 1), (0, 2))))
        with self.assertRaises(ValueError):  # lỗ nằm ngoài biên
            decompose(Polygon(box(0, 0, 10, 10), (box(20, 0, 22, 2, hole=True),)))


class RandomPolygonTest(unittest.TestCase):
    def test_reproducible_and_counts(self):
        a = random_polygon(60, 4, seed=7)
        self.assertEqual(a, random_polygon(60, 4, seed=7))
        self.assertNotEqual(a, random_polygon(60, 4, seed=8))
        self.assertEqual(len(a.holes), 4)
        self.assertEqual(len(a.outer) + sum(map(len, a.holes)), 60)

    def test_valid_and_oriented(self):
        for n, h in ((3, 0), (11, 1), (23, 5), (200, 20), (1000, 100)):
            for seed in range(5):
                p = random_polygon(n, h, seed)
                region = shapely.Polygon(p.outer, p.holes)
                self.assertTrue(region.is_valid, (n, h, seed))
                self.assertTrue(region.exterior.is_ccw)
                self.assertTrue(all(not ring.is_ccw for ring in region.interiors))

    def test_too_few_vertices(self):
        with self.assertRaises(ValueError):
            random_polygon(10, 1, 0)


if __name__ == "__main__":
    unittest.main()
