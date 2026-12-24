# CCPP: Boustrophedon decomposition & GTSP (Chủ đề 5)

## Định nghĩa bài toán (đầy đủ ở `report/sections/problem.tex`)

- **Vào:** đa giác `P` có lỗ `H1..Hh` (tổng `n` đỉnh), bề rộng vệt quét `w`.
- **Phân rã:** `P \ ∪Hi` thành các ô đơn `C1..Cm`.
- **Đỉnh:** mỗi ô `Ci` có tập phương án quét `Vi`; `V = ∪Vi`, các `Vi` rời nhau.
- **Chi phí:** `c(p)` là chi phí quét trong ô; `d(p, q)` là đường ngắn nhất trong `P \ ∪Hi`
  từ điểm ra của `p` đến điểm vào của `q`.
- **Ra:** chu trình chọn đúng một `p ∈ Vi` cho mỗi `i`, cực tiểu `Σ c(p) + Σ d(p, q)` (E-GTSP).

## Cài đặt và chạy test

Cần Python >= 3.11 và [uv](https://docs.astral.sh/uv/). Chạy mọi lệnh từ thư mục gốc của repo.

```bash
uv sync
```

```bash
uv run python -m unittest discover -s tests -v
```

Không dùng uv: cài `numpy`, `shapely>=2.0`, `matplotlib`, `scipy`, rồi thay `uv run python` bằng
`PYTHONPATH=src python3`.

## Pipeline và phân công

Mọi hàm dưới đây đã cài và có test.

| Hàm | File | Người |
|---|---|---|
| `decompose`, `random_polygon` | `src/ccpp/decompose.py` | B (Trung) |
| `min_width`, `sweep_patterns`, `cost_matrix` | `src/ccpp/sweep.py` | C (Kiên) |
| `build_instance`, `straight_line_transfer`, `optimality_gap` | `src/ccpp/graph.py` | A (Quân) |
| `solve_held_karp`, `solve_brute_force`, `noon_bean`, `decode_atsp_tour` | `src/ccpp/solve_exact.py` | A (Quân) |
| `solve_tsp_2opt`, `solve_gtsp` | `src/ccpp/solve_heuristic.py` | D (Linh) |
| `evaluate` | `src/ccpp/metrics.py` | D (Linh) |
| `assemble_path` | `src/ccpp/pipeline.py` | C (Kiên) |

Dùng chung: `types.py`, `cost.py`, `io.py`, `fake.py`.

`decompose_tmp.py` là bản phân rã tạm C dùng trước khi có bản của B. `load_part_b()` trong file đó
nay trả về bản của B; `scripts/ablation_sweep.py`, `scripts/demo_sweep.py` và `tests/test_part_c.py`
còn import file này.

## Ví dụ

```python
from ccpp.decompose import decompose
from ccpp.graph import build_instance
from ccpp.io import load_polygon
from ccpp.metrics import evaluate
from ccpp.pipeline import assemble_path
from ccpp.solve_heuristic import solve_gtsp
from ccpp.sweep import cost_matrix, sweep_patterns

spacing = 3.0
polygon = load_polygon("data/eth/epfl.json")
patterns = sweep_patterns(decompose(polygon), spacing)
instance = build_instance(patterns, cost_matrix(polygon, patterns))
solution = solve_gtsp(instance, seed=0)
path = assemble_path(polygon, instance, solution)
print(evaluate(polygon, path, spacing, compute_time=0.0))
```

- Ô do `decompose` trả về đơn điệu theo x nhưng **không nhất thiết lồi**.
- `solve_held_karp(instance)` cho lời giải tối ưu, chỉ dùng được tới khoảng 16 ô.
- `straight_line_transfer(patterns)` bỏ qua lỗ, chỉ dùng cho dữ liệu giả (`ccpp.fake.fake_instance`).

## Dữ liệu

- `data/*.json`: đa giác nhỏ cho test và demo.
- `data/eth/*.json`: ba đa giác chuyển từ `polygon_coverage_planning`; nguồn ghi trong trường `source`.
- Đa giác ngẫu nhiên: `random_polygon(n_vertices, n_holes, seed)`.

## Tái tạo kết quả

| Lệnh | Kết quả | Người |
|---|---|---|
| `uv run python scripts/optimality_gap.py` | `results/optimality_gap_fake.csv` (dữ liệu giả) | A |
| `uv run python scripts/decompose_scaling.py` | `results/decompose_scaling.*`, `results/decompose_profile.txt` | B |
| `uv run python scripts/decomposition_demo.py` | `results/decomposition_demo.gif`, `.pdf` | B |
| `uv run python scripts/ablation_sweep.py` | `results/ablation_sweep.csv`, `results/ablation_sweep_summary.csv` | C |
| `uv run python scripts/demo_sweep.py [đa_giác.json]` | `report/figures/{sweep_patterns,visibility,tour}.png` | C |
| `uv run python scripts/experiments_d.py [gap] [scaling] [ablation] [metrics]` | `results/d_*.csv`, `results/d_scaling.png` (khoảng 30 phút) | D |

Seed cố định trong script. Các cột thời gian chạy phụ thuộc máy.


## Báo cáo

Theo template HCMUT (`report/hcmut.sty`), biên dịch bằng pdflatex, chạy 2 lần để có mục lục và số trang:

```bash
cd report && pdflatex main.tex && pdflatex main.tex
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

- `data/eth/*.json` chuyển từ các đa giác ví dụ của repo trên (GPL-3.0).
- Mô hình thời gian bay (`segment_time` trong `src/ccpp/cost.py`) cùng `v_max = 3`, `a_max = 1`
  lấy theo repo trên; viết lại bằng Python, không chép mã.
- Held–Karp, Noon–Bean, vét cạn, dựng đồ thị: tự viết theo tài liệu, không dùng mã tác giả
  (có dùng công cụ AI, khai báo trong phụ lục báo cáo).
