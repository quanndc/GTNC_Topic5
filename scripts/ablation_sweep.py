"""Ablation tập hướng quét (phụ trách: C).

Giữ nguyên phân rã, ma trận chi phí và solver (solve_gtsp, cùng seed); chỉ đổi tập
phương án quét của mỗi ô. Mỗi cấu hình được so theo cặp với "all" trên cùng đa giác.

Chạy: PYTHONPATH=src python3 scripts/ablation_sweep.py
Ghi results/ablation_sweep.csv (từng lần chạy) và results/ablation_sweep_summary.csv.
"""

import csv
import math
import statistics
import time
from pathlib import Path

from ccpp.cost import tour_cost
from ccpp.decompose_tmp import load_part_b
from ccpp.graph import build_instance
from ccpp.io import load_polygon
from ccpp.metrics import evaluate
from ccpp.pipeline import assemble_path
from ccpp.solve_heuristic import solve_gtsp
from ccpp.sweep import cost_matrix, sweep_patterns

ROOT = Path(__file__).parent.parent
SPACING = 3.0
HOLES = (0, 2, 4, 6, 8)
SEEDS = range(8)
CONFIGS = {
    # Phân rã quét theo x nên góc pi/2 hợp lệ cho mọi ô.
    "fixed_1": dict(angle=math.pi / 2, single=True),  # một hướng, một điểm vào
    "fixed": dict(angle=math.pi / 2),  # một hướng, 4 điểm vào / ra
    "best1": dict(max_directions=1),  # hướng ít lượt nhất của từng ô
    "best2": dict(max_directions=2),
    "all": dict(),  # mọi hướng cạnh hợp lệ (như bài báo)
    "all_full": dict(full_coverage=True),  # thêm: chia dày để phủ kín cạnh xiên
}


def instances(random_polygon):
    for path in sorted((ROOT / "data" / "eth").glob("*.json")):
        yield path.stem, "eth", load_polygon(path)
    for holes in HOLES:
        for seed in SEEDS:
            yield f"random_h{holes}_s{seed}", f"h={holes}", random_polygon(12 + 5 * holes, holes, seed)


def run(polygon, cells, single=False, **options):
    start = time.perf_counter()
    patterns = sweep_patterns(cells, SPACING, **options)
    if single:
        first = {}
        for p in patterns:
            first.setdefault(p.cell_id, p)
        patterns = list(first.values())
    instance = build_instance(patterns, cost_matrix(polygon, patterns))
    setup = time.perf_counter() - start
    solution = solve_gtsp(instance, seed=0)
    total = time.perf_counter() - start
    metrics = evaluate(polygon, assemble_path(polygon, instance, solution), SPACING, total)
    inside = sum(instance.patterns[i].cost for i in solution.tour)
    return {
        "patterns": len(patterns),
        "flight_time": round(solution.cost, 3),
        "sweep_time": round(inside, 3),
        "transfer_time": round(tour_cost(instance, solution.tour) - inside, 3),
        "length": round(metrics.length, 3),
        "turns": metrics.turns,
        "coverage": round(metrics.coverage, 6),
        "overlap": round(metrics.overlap, 6),
        "setup_seconds": round(setup, 4),
        "total_seconds": round(total, 4),
    }


def write(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    decompose, random_polygon, source = load_part_b()
    print("phân rã:", source)
    rows = []
    for name, group, polygon in instances(random_polygon):
        cells = decompose(polygon)
        for config, options in CONFIGS.items():
            rows.append({"instance": name, "group": group, "cells": len(cells), "config": config}
                        | run(polygon, cells, **options))
        print(name, len(cells), *(r["flight_time"] for r in rows[-len(CONFIGS):]), sep="\t", flush=True)

    reference = {r["instance"]: r["flight_time"] for r in rows if r["config"] == "all"}
    summary = []
    for config in CONFIGS:
        mine = [r for r in rows if r["config"] == config]
        extra = [100 * (r["flight_time"] / reference[r["instance"]] - 1) for r in mine]
        mean = lambda key: statistics.fmean(r[key] for r in mine)
        summary.append({
            "config": config,
            "instances": len(mine),
            "patterns_mean": round(mean("patterns"), 1),
            "extra_time_mean_pct": round(statistics.fmean(extra), 2),
            "extra_time_sd_pct": round(statistics.stdev(extra), 2),
            "extra_time_min_pct": round(min(extra), 2),
            "extra_time_max_pct": round(max(extra), 2),
            "worse_than_all": sum(e > 1e-3 for e in extra),
            "turns_mean": round(mean("turns"), 1),
            "coverage_mean_pct": round(100 * mean("coverage"), 2),
            "coverage_min_pct": round(100 * min(r["coverage"] for r in mine), 2),
            "setup_seconds_mean": round(mean("setup_seconds"), 3),
            "total_seconds_mean": round(mean("total_seconds"), 3),
        })
    write(ROOT / "results" / "ablation_sweep.csv", rows)
    write(ROOT / "results" / "ablation_sweep_summary.csv", summary)
    for row in summary:
        print(*row.values(), sep="\t")


if __name__ == "__main__":
    main()
