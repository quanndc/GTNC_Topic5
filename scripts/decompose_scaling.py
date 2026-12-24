"""Phụ trách: B. Đo thời gian decompose theo n và theo h, vẽ log-log, profiling.

Chạy: PYTHONPATH=src python3 scripts/decompose_scaling.py
"""

import cProfile
import csv
import io
import platform
import pstats
import statistics
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ccpp.decompose import decompose, random_polygon

RESULTS = Path(__file__).parent.parent / "results"
SEEDS = (0, 1, 2)
REPEATS = 3


def measure(n: int, h: int) -> tuple[float, float]:
    """(trung vị thời gian, trung bình số ô) trên các seed."""
    times, cells = [], []
    for seed in SEEDS:
        polygon = random_polygon(n, h, seed)
        for _ in range(REPEATS):
            start = time.perf_counter()
            result = decompose(polygon)
            times.append(time.perf_counter() - start)
        cells.append(len(result))
    return statistics.median(times), statistics.mean(cells)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định cp1252
    series = {
        "n": [(n, 10) for n in (100, 200, 400, 800, 1600, 3200, 6400, 12800, 25600, 51200)],
        "h": [(4000, h) for h in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512)],
    }
    rows = []
    figure, axes = plt.subplots(1, 2, figsize=(10, 4))
    for axis, (name, sizes) in zip(axes, series.items()):
        xs, ys = [], []
        for n, h in sizes:
            seconds, cells = measure(n, h)
            rows.append((name, n, h, f"{cells:.1f}", f"{seconds:.6f}"))
            xs.append(n if name == "n" else h)
            ys.append(seconds)
            print(f"theo {name}: n={n} h={h} cells={cells:.1f} t={seconds:.4f}s")
        slope = np.polyfit(np.log(xs), np.log(ys), 1)[0]
        print(f"độ dốc log-log theo {name}: {slope:.3f}")
        axis.loglog(xs, ys, "o-", label=f"đo được (độ dốc {slope:.2f})")
        if name == "n":
            reference = [ys[-1] * (x * np.log(x)) / (xs[-1] * np.log(xs[-1])) for x in xs]
            axis.loglog(xs, reference, "--", label="c · n log n")
        axis.set_xlabel("số đỉnh n (h = 10)" if name == "n" else "số lỗ h (n = 4000)")
        axis.set_ylabel("thời gian (s)")
        axis.grid(True, which="both", alpha=0.3)
        axis.legend()
    figure.tight_layout()
    figure.savefig(RESULTS / "decompose_scaling.pdf")
    figure.savefig(RESULTS / "decompose_scaling.png", dpi=150)

    with open(RESULTS / "decompose_scaling.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("series", "n", "h", "cells_mean", "seconds_median"))
        writer.writerows(rows)

    polygon = random_polygon(51200, 10, 0)
    profiler = cProfile.Profile()
    profiler.runcall(decompose, polygon)
    out = io.StringIO()
    pstats.Stats(profiler, stream=out).strip_dirs().sort_stats("tottime").print_stats(10)
    header = f"decompose, n=51200 h=10 seed=0, Python {platform.python_version()}, {platform.platform()}\n"
    (RESULTS / "decompose_profile.txt").write_text(header + out.getvalue(), encoding="utf-8")


if __name__ == "__main__":
    main()
