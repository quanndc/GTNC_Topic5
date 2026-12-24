"""Hình minh hoạ phần C: calipers, bốn phương án quét, đường bay hoàn chỉnh.

Chạy: PYTHONPATH=src python3 scripts/demo_sweep.py [đa_giác.json]
Ghi report/figures/{sweep_patterns,visibility,tour}.png.
"""

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely
from matplotlib.collections import LineCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path as Outline

from ccpp.cost import path_time
from ccpp.decompose_tmp import load_part_b
from ccpp.graph import build_instance
from ccpp.io import load_polygon
from ccpp.metrics import count_turns
from ccpp.pipeline import assemble_path
from ccpp.solve_heuristic import solve_gtsp
from ccpp.sweep import VisibilityGraph, cost_matrix, min_width, rotate, sweep_directions, sweep_patterns
from ccpp.types import Cell

ROOT = Path(__file__).parent.parent
SPACING = 3.0
INK, MUTED, SWEEP, MOVE = "#1f2933", "#9aa5b1", "#1f6feb", "#d9480f"


def fill(ax, shape, **style):
    for part in shapely.get_parts(shape):
        if part.geom_type == "Polygon":
            rings = [part.exterior, *part.interiors]
            ax.add_patch(PathPatch(Outline.make_compound_path(*(Outline(r.coords) for r in rings)), **style))


def draw_region(ax, polygon):
    free = shapely.Polygon(polygon.outer, polygon.holes)
    ax.set_facecolor("white")
    fill(ax, shapely.Polygon(polygon.outer), facecolor="#f5f7fa", edgecolor=INK, lw=1.5, zorder=0)
    fill(ax, shapely.MultiPolygon([shapely.Polygon(h) for h in polygon.holes]),
         facecolor="#616e7c", edgecolor=INK, lw=1, zorder=3)
    x0, y0, x1, y1 = free.bounds
    pad = 0.03 * max(x1 - x0, y1 - y0)
    ax.set(xlim=(x0 - pad, x1 + pad), ylim=(y0 - pad, y1 + pad), aspect="equal")
    ax.axis("off")


def figure_patterns(path):
    """Hàng trên: calipers và các hướng. Hàng dưới: bốn phương án của hướng tốt nhất."""
    cell = Cell(0, ((0.0, 0.0), (34.0, 0.0), (42.0, 12.0), (30.0, 22.0), (4.0, 17.0)))
    fig, axes = plt.subplots(2, 4, figsize=(14, 5.6), layout="constrained")
    shape = shapely.Polygon(cell.boundary)
    width, angle = min_width(list(cell.boundary))
    directions = sweep_directions(cell)

    def base(ax, title):
        fill(ax, shape, facecolor="#f5f7fa", edgecolor=INK, lw=1.5)
        ax.set(xlim=(-7, 49), ylim=(-7, 29), aspect="equal")
        ax.set_title(title, fontsize=11)
        ax.axis("off")

    base(axes[0, 0], f"Rotating calipers\nbề rộng nhỏ nhất {width:.1f} m, góc {math.degrees(angle):.0f}°")
    ys = [y for _, y in rotate(cell.boundary, -angle)]
    for y in (min(ys), max(ys)):
        axes[0, 0].plot(*zip(*rotate(((-60.0, y), (100.0, y)), angle)), color=MOVE, lw=1.5, ls="--")
    for ax, (height, a) in zip(axes[0, 1:], directions):
        p = sweep_patterns([cell], SPACING, angle=a)[0]
        base(ax, f"Quét góc {math.degrees(a):.0f}°: bề cao {height:.1f} m\n{p.cost:.0f} s, {count_turns(list(p.waypoints))} lần quay")
        ax.plot(*zip(*p.waypoints), color=SWEEP, lw=1.6)
    names = ("lượt đầu sang phải, xuôi", "lượt đầu sang phải, ngược", "lượt đầu sang trái, xuôi", "lượt đầu sang trái, ngược")
    for ax, name, p in zip(axes[1], names, sweep_patterns([cell], SPACING, max_directions=1)):
        base(ax, name)
        ax.plot(*zip(*p.waypoints), color=SWEEP, lw=1.6)
        ax.plot(*p.entry, "o", color="#2b8a3e", ms=9, label="vào")
        ax.plot(*p.exit, "s", color=MOVE, ms=8, label="ra")
    axes[1, 0].legend(loc="lower right", fontsize=9, frameon=False, ncols=2)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def figure_visibility(polygon, instance, path):
    """Đồ thị nhìn thấy trên đỉnh lõm và đường nối đắt nhất trong ma trận chi phí."""
    fig, ax = plt.subplots(figsize=(8, 7), layout="constrained")
    draw_region(ax, polygon)
    graph = VisibilityGraph(polygon)
    seen = graph._direct(graph.nodes, graph.nodes) < math.inf
    ax.add_collection(LineCollection(
        [(a, b) for i, a in enumerate(graph.nodes) for j, b in enumerate(graph.nodes) if i < j and seen[i, j]],
        colors=MUTED, linewidths=0.5, zorder=1))
    ax.scatter(*graph.nodes.T, s=14, color=INK, zorder=4)
    pairs = ((i, j) for i, row in enumerate(instance.transfer) for j, t in enumerate(row) if t < math.inf)
    i, j = max(pairs, key=lambda ij: instance.transfer[ij[0]][ij[1]])
    link = graph.path(instance.patterns[i].exit, instance.patterns[j].entry)
    ax.plot(*zip(*link), color=MOVE, lw=3, zorder=5)
    ax.scatter(*zip(link[0], link[-1]), s=70, color=MOVE, zorder=6)
    ax.set_title(f"{len(graph.nodes)} đỉnh lõm; đường nối đắt nhất trong ma trận: {path_time(link):.1f} s, {len(link) - 1} đoạn")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def legs(instance, solution, path):
    """Tách đường bay thành từng đoạn (đầu, cuối, có phải đoạn quét không)."""
    result, i = [], 0
    for index in solution.tour:
        points = instance.patterns[index].waypoints
        while path[i] != points[0]:
            result.append((path[i], path[i + 1], False))
            i += 1
        for a, b in zip(points, points[1:]):
            result.append((a, b, True))
        i += len(points) - 1
    result += [(a, b, False) for a, b in zip(path[i:], path[i + 1:])]
    return result


def draw_tour(ax, polygon, cells, segments):
    draw_region(ax, polygon)
    for cell in cells:
        ax.plot(*zip(*cell.boundary, cell.boundary[0]), color=MUTED, lw=0.7, ls=":", zorder=1)
    for sweep, color, width, label in ((True, SWEEP, 1.3, "quét"), (False, MOVE, 1.6, "đường nối")):
        ax.add_collection(LineCollection([(a, b) for a, b, s in segments if s == sweep],
                                         colors=color, linewidths=width, label=label, zorder=5))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("polygon", nargs="?", default=ROOT / "data" / "eth" / "epfl.json")
    options = parser.parse_args()
    figures = ROOT / "report" / "figures"
    figures.mkdir(parents=True, exist_ok=True)

    figure_patterns(figures / "sweep_patterns.png")
    polygon = load_polygon(options.polygon)
    cells = load_part_b()[0](polygon)
    patterns = sweep_patterns(cells, SPACING)
    instance = build_instance(patterns, cost_matrix(polygon, patterns))
    solution = solve_gtsp(instance, seed=0)
    path = assemble_path(polygon, instance, solution)
    segments = legs(instance, solution, path)
    figure_visibility(polygon, instance, figures / "visibility.png")
    fig, ax = plt.subplots(figsize=(8, 7), layout="constrained")
    draw_tour(ax, polygon, cells, segments)
    ax.set_title(f"{len(cells)} ô, {len(patterns)} phương án, thời gian bay {solution.cost:.0f} s")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=2, frameon=False)
    fig.savefig(figures / "tour.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
