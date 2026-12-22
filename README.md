# CCPP: Boustrophedon decomposition & GTSP (Chủ đề 5)

## Định nghĩa bài toán (đầy đủ ở `report/sections/problem.tex`)

- **Vào:** đa giác `P` có lỗ `H1..Hh` (tổng `n` đỉnh), bề rộng vệt quét `w`.
- **Phân rã:** `P \ ∪Hi` thành các ô đơn `C1..Cm`.
- **Đỉnh:** mỗi ô `Ci` có tập phương án quét `Vi`; `V = ∪Vi`, các `Vi` rời nhau.
- **Chi phí:** `c(p)` là chi phí quét trong ô; `d(p, q)` là đường ngắn nhất trong `P \ ∪Hi`
  từ điểm ra của `p` đến điểm vào của `q`.
- **Ra:** chu trình chọn đúng một `p ∈ Vi` cho mỗi `i`, cực tiểu `Σ c(p) + Σ d(p, q)` (E-GTSP).

## Chạy

Test của khung chỉ cần Python >= 3.11, không cần cài gì:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Khi bắt đầu viết thuật toán, cài thư viện (numpy, shapely, matplotlib, scipy, pytest):

```bash
uv sync
```

## Pipeline và phân công

| Hàm | File | Người |
|---|---|---|
| `decompose`, `random_polygon` ✅ | `src/ccpp/decompose.py` | B (Trung) |
| `min_width` ✅, `sweep_patterns` ✅, `cost_matrix` | `src/ccpp/sweep.py` | C |
| `build_instance`, `straight_line_transfer`, `optimality_gap` ✅ | `src/ccpp/graph.py` | A (Quân) |
| `solve_held_karp`, `solve_brute_force`, `noon_bean`, `decode_atsp_tour` ✅ | `src/ccpp/solve_exact.py` | A (Quân) |
| `solve_tsp_2opt`, `solve_gtsp` | `src/ccpp/solve_heuristic.py` | D |
| `evaluate` | `src/ccpp/metrics.py` | D |

✅ = đã cài và có test; các hàm khác còn là khai báo.

Dùng chung (đã viết): `types.py`, `cost.py`, `io.py`, `fake.py`.

## Dữ liệu giả cho A và D

```python
from ccpp.fake import fake_instance

cells, instance = fake_instance(n_cells=8, seed=0)
```

## Ghép pipeline

```python
from ccpp.graph import build_instance, straight_line_transfer
from ccpp.solve_exact import solve_held_karp

patterns = sweep_patterns(decompose(polygon), spacing)   # B, C
transfer = cost_matrix(polygon, patterns)                # C; tạm: straight_line_transfer(patterns)
solution = solve_held_karp(build_instance(patterns, transfer))
```

`straight_line_transfer` bỏ qua lỗ, chỉ dùng tạm cho đến khi có `cost_matrix`.

## Thí nghiệm của A

```bash
PYTHONPATH=src python3 scripts/optimality_gap.py
```

Ghi `results/optimality_gap_fake.csv` (dữ liệu giả; cột gap trống đến khi D cài solver).

## Thí nghiệm của B

```bash
PYTHONPATH=src python3 scripts/decompose_scaling.py    # results/decompose_scaling.*, decompose_profile.txt
PYTHONPATH=src python3 scripts/decomposition_demo.py   # results/decomposition_demo.gif, .pdf
```

Ô trả về đơn điệu theo x nhưng **không nhất thiết lồi**.

## Báo cáo

```bash
tectonic report/main.tex
```

## Quyết định tạm, cả nhóm cần xác nhận

1. Ngôn ngữ Python.
2. Chi phí là **thời gian bay** (`v_max = 3`, `a_max = 1`, dừng ở mỗi waypoint); độ dài báo cáo riêng.
3. Tour là chu trình kín, không có điểm xuất phát / về cố định.
4. Mọi solver nhận `GTSPInstance` và trả `Solution`.
5. `noon_bean` trả về `(ma_trận, M)`.

Cần hỏi giảng viên: "lower bound (Held–Karp / ILP)" trong đề nghĩa là cận dưới (1-tree, LP)
hay chấp nhận lời giải chính xác bằng Held–Karp DP như hiện tại.

## Tham khảo

- Choset, *Coverage of known spaces: the boustrophedon cellular decomposition*, Autonomous Robots 2000.
- Bähnemann et al., FSR 2019, arXiv:1907.09224.
- https://github.com/ethz-asl/polygon_coverage_planning (GPL-3.0).

## Nguồn và phần tự viết

- Mô hình thời gian bay (`segment_time` trong `src/ccpp/cost.py`) cùng `v_max = 3`, `a_max = 1`
  lấy theo repo trên; viết lại bằng Python, không chép mã.
- Held–Karp, Noon–Bean, vét cạn, dựng đồ thị: tự viết theo tài liệu, không dùng mã tác giả
  (có dùng công cụ AI, khai báo trong phụ lục báo cáo).
