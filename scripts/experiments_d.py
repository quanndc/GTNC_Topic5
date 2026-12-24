"""Thí nghiệm của D: gap trên đa giác thật, scaling, ablation local search, metric đường bay.

Dùng cùng 43 đa giác với ablation của C (scripts/ablation_sweep.py) và cùng pipeline
decompose -> sweep_patterns (mọi hướng) -> cost_matrix.

Chạy: PYTHONPATH=src python3 scripts/experiments_d.py [gap] [scaling] [ablation] [metrics]
(không đối số = chạy cả bốn). Ghi results/d_*.csv và results/d_scaling.png.
"""

import csv
import statistics
import sys
import time
from pathlib import Path

from ablation_sweep import SPACING, instances
from ccpp.decompose import decompose, random_polygon
from ccpp.graph import build_instance, optimality_gap
from ccpp.io import load_polygon
from ccpp.metrics import evaluate
from ccpp.pipeline import assemble_path
from ccpp.solve_exact import solve_held_karp
from ccpp.solve_heuristic import solve_gtsp_with_stats, solve_tsp_2opt
from ccpp.sweep import cost_matrix, sweep_patterns

RESULTS = Path(__file__).parent.parent / "results"
GAP_MAX_CELLS = 13  # Held-Karp mất ~45 s ở 13 ô (Python thuần)
SCALING_HOLES = (2, 4, 8, 16, 32, 64)
SCALING_SEEDS = range(3)
ABLATION = {
    "full": dict(),
    "no_cluster": dict(moves=("2opt", "relocate")),
    "no_2opt": dict(moves=("cluster", "relocate")),
    "no_relocate": dict(moves=("cluster", "2opt")),
    "cluster_only": dict(moves=("cluster",)),
    "greedy_only": dict(moves=()),
    "restarts_1": dict(restarts=1),
    "restarts_5": dict(restarts=5),
    "restarts_20": dict(restarts=20),
}


def make_instance(polygon):
    start = time.perf_counter()
    patterns = sweep_patterns(decompose(polygon), SPACING)
    instance = build_instance(patterns, cost_matrix(polygon, patterns))
    return instance, time.perf_counter() - start


def timed(solver, *args, **kwargs):
    start = time.perf_counter()
    result = solver(*args, **kwargs)
    return result, time.perf_counter() - start


def write(name, rows):
    path = RESULTS / name
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("ghi", path)


def gap():
    rows = []
    for name, group, polygon in instances(random_polygon):
        instance, _ = make_instance(polygon)
        m = len(instance.clusters)
        if not 2 <= m <= GAP_MAX_CELLS:
            continue
        exact, t_exact = timed(solve_held_karp, instance)
        tsp, t_tsp = timed(solve_tsp_2opt, instance)
        (gtsp, rounds), t_gtsp = timed(solve_gtsp_with_stats, instance, 0)
        rows.append({
            "instance": name, "group": group, "cells": m, "nodes": len(instance.patterns),
            "optimal": round(exact.cost, 3),
            "gap_tsp": round(optimality_gap(tsp.cost, exact.cost), 6),
            "gap_gtsp": round(optimality_gap(gtsp.cost, exact.cost), 6),
            "rounds_gtsp": rounds,
            "seconds_exact": round(t_exact, 4), "seconds_tsp": round(t_tsp, 4), "seconds_gtsp": round(t_gtsp, 4),
        })
        print(*rows[-1].values(), sep="\t", flush=True)
    write("d_gap.csv", rows)


def scaling():
    rows = []
    for holes in SCALING_HOLES:
        for seed in SCALING_SEEDS:
            instance, t_setup = make_instance(random_polygon(12 + 5 * holes, holes, seed))
            tsp, t_tsp = timed(solve_tsp_2opt, instance)
            (gtsp, rounds), t_gtsp = timed(solve_gtsp_with_stats, instance, seed)
            rows.append({
                "holes": holes, "seed": seed, "cells": len(instance.clusters), "nodes": len(instance.patterns),
                "seconds_setup": round(t_setup, 3), "seconds_tsp": round(t_tsp, 3),
                "seconds_gtsp": round(t_gtsp, 3), "rounds_gtsp": rounds,
                "gtsp_vs_tsp": round(gtsp.cost / tsp.cost - 1, 6),
            })
            print(*rows[-1].values(), sep="\t", flush=True)
    write("d_scaling.csv", rows)
    plot_scaling(rows)


def plot_scaling(rows):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    for key, label in (("seconds_setup", "ma trận chi phí (C)"), ("seconds_gtsp", "heuristic GTSP, 10 lần"),
                       ("seconds_tsp", "baseline")):
        ax.loglog([r["cells"] for r in rows], [r[key] for r in rows], "o", label=label, alpha=0.8)
    ax.set_xlabel("số ô $m$")
    ax.set_ylabel("thời gian (s)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(RESULTS / "d_scaling.png", dpi=200)
    print("ghi", RESULTS / "d_scaling.png")


def ablation():
    rows = []
    for name, group, polygon in instances(random_polygon):
        instance, _ = make_instance(polygon)
        if len(instance.clusters) < 2:
            continue
        for config, options in ABLATION.items():
            (solution, rounds), seconds = timed(solve_gtsp_with_stats, instance, 0, **options)
            rows.append({"instance": name, "cells": len(instance.clusters), "config": config,
                         "cost": round(solution.cost, 3), "rounds": rounds, "seconds": round(seconds, 4)})
        print(name, *(r["cost"] for r in rows[-len(ABLATION):]), sep="\t", flush=True)
    write("d_ablation.csv", rows)

    reference = {r["instance"]: r["cost"] for r in rows if r["config"] == "full"}
    summary = []
    for config in ABLATION:
        mine = [r for r in rows if r["config"] == config]
        extra = [100 * (r["cost"] / reference[r["instance"]] - 1) for r in mine]
        summary.append({
            "config": config, "instances": len(mine),
            "extra_mean_pct": round(statistics.fmean(extra), 3),
            "extra_max_pct": round(max(extra), 3),
            "worse_than_full": sum(e > 1e-3 for e in extra),
            "better_than_full": sum(e < -1e-3 for e in extra),
            "rounds_mean": round(statistics.fmean(r["rounds"] for r in mine), 1),
            "seconds_mean": round(statistics.fmean(r["seconds"] for r in mine), 3),
        })
    write("d_ablation_summary.csv", summary)


def metrics():
    rows = []
    for path in sorted((Path(__file__).parent.parent / "data" / "eth").glob("*.json")):
        polygon = load_polygon(path)
        instance, t_setup = make_instance(polygon)
        for method, solve in (("tsp_2opt", solve_tsp_2opt), ("gtsp", lambda i: solve_gtsp_with_stats(i, 0)[0])):
            solution, seconds = timed(solve, instance)
            m = evaluate(polygon, assemble_path(polygon, instance, solution), SPACING, t_setup + seconds)
            rows.append({
                "polygon": path.stem, "cells": len(instance.clusters), "method": method,
                "flight_time": round(m.flight_time, 1), "length": round(m.length, 1), "turns": m.turns,
                "coverage_pct": round(100 * m.coverage, 2), "overlap_pct": round(100 * m.overlap, 2),
                "compute_seconds": round(m.compute_time, 3),
            })
            print(*rows[-1].values(), sep="\t", flush=True)
    write("d_metrics.csv", rows)


if __name__ == "__main__":
    for step in sys.argv[1:] or ["gap", "scaling", "ablation", "metrics"]:
        {"gap": gap, "scaling": scaling, "ablation": ablation, "metrics": metrics}[step]()
