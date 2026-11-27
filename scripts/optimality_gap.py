"""Thời gian Held-Karp và optimality gap của heuristic (phụ trách: A).

Hiện chạy trên DỮ LIỆU GIẢ (ô chữ nhật, bay thẳng). Khi có decompose,
sweep_patterns, cost_matrix thì đổi make_instance. Cột gap để trống cho
đến khi solver của D được cài.

Chạy: PYTHONPATH=src python3 scripts/optimality_gap.py
"""

import csv
import time
from pathlib import Path

from ccpp.fake import fake_instance
from ccpp.graph import optimality_gap
from ccpp.solve_exact import solve_held_karp
from ccpp.solve_heuristic import solve_gtsp, solve_tsp_2opt

OUTPUT = Path(__file__).parent.parent / "results" / "optimality_gap_fake.csv"
SIZES = range(4, 13, 2)
SEEDS = range(3)


def make_instance(n_cells, seed):
    return fake_instance(n_cells, seed)[1]


def gap_or_blank(solver, instance, optimal):
    try:
        return f"{optimality_gap(solver(instance).cost, optimal):.6f}"
    except NotImplementedError:
        return ""


def main():
    fields = ["cells", "seed", "nodes", "optimal_cost", "exact_seconds", "gap_tsp", "gap_gtsp"]
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fields)
        writer.writeheader()
        for n_cells in SIZES:
            for seed in SEEDS:
                instance = make_instance(n_cells, seed)
                start = time.perf_counter()
                exact = solve_held_karp(instance)
                row = {
                    "cells": n_cells,
                    "seed": seed,
                    "nodes": len(instance.patterns),
                    "optimal_cost": f"{exact.cost:.3f}",
                    "exact_seconds": f"{time.perf_counter() - start:.4f}",
                    "gap_tsp": gap_or_blank(solve_tsp_2opt, instance, exact.cost),
                    "gap_gtsp": gap_or_blank(lambda i: solve_gtsp(i, seed), instance, exact.cost),
                }
                writer.writerow(row)
                handle.flush()
                print(*row.values(), sep="\t")


if __name__ == "__main__":
    main()
