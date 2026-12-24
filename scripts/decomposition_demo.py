"""Phụ trách: B. Ảnh và animation phân rã cho báo cáo / video.

Chạy: PYTHONPATH=src python3 scripts/decomposition_demo.py [polygon.json]
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely
from matplotlib.animation import FuncAnimation, PillowWriter

from ccpp.decompose import decompose
from ccpp.io import load_polygon

ROOT = Path(__file__).parent.parent
FRAMES = 80


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data" / "decomposition_demo.json"
    polygon = load_polygon(path)
    cells = [shapely.Polygon(c.boundary) for c in decompose(polygon)]
    x_min, y_min, x_max, y_max = shapely.Polygon(polygon.outer).bounds
    colors = plt.get_cmap("tab20")
    figure, axis = plt.subplots(figsize=(8, 5.5))

    def draw(sweep_x: float) -> None:
        axis.clear()
        axis.set_aspect("equal")
        axis.set_xlim(x_min - 1, x_max + 1)
        axis.set_ylim(y_min - 1, y_max + 1)
        for ring in (polygon.outer, *polygon.holes):
            axis.plot(*zip(*ring, ring[0]), color="black", linewidth=1)
        for hole in polygon.holes:
            axis.fill(*zip(*hole), color="0.6")
        done = shapely.box(x_min - 1, y_min - 1, sweep_x, y_max + 1)
        for i, cell in enumerate(cells):
            part = cell.intersection(done)
            if part.area > 1e-9:
                axis.fill(*part.exterior.xy, color=colors(i % 20), alpha=0.6)
                axis.annotate(str(i), part.representative_point().coords[0], ha="center", va="center")
        if sweep_x < x_max:
            axis.axvline(sweep_x, color="red")
        axis.set_title(f"Phân rã boustrophedon: {len(cells)} ô")

    draw(x_max)
    figure.savefig(ROOT / "results" / "decomposition_demo.pdf")
    positions = [x_min + (x_max - x_min) * k / FRAMES for k in range(FRAMES + 1)] + [x_max] * 20
    FuncAnimation(figure, draw, frames=positions).save(
        ROOT / "results" / "decomposition_demo.gif", writer=PillowWriter(fps=10)
    )


if __name__ == "__main__":
    main()
