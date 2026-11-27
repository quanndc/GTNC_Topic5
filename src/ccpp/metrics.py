"""Phụ trách: D."""

from dataclasses import dataclass

from ccpp.types import Point, Polygon


@dataclass(frozen=True)
class Metrics:
    coverage: float  # tỉ lệ diện tích được phủ, 0..1
    overlap: float  # diện tích bị quét lặp / diện tích đa giác
    length: float  # m
    turns: int
    flight_time: float  # s
    compute_time: float  # s


def evaluate(polygon: Polygon, path: list[Point], spacing: float, compute_time: float) -> Metrics:
    raise NotImplementedError("D: tính metric")
