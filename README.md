# CCPP: Boustrophedon decomposition & GTSP (Chủ đề 5)

Bài tập lớn môn Thuật toán nâng cao. Cho một vùng đa giác có lỗ, chương trình tìm đường bay quét kín vùng đó:
chia vùng thành các ô, sinh các phương án quét zig-zag cho từng ô, rồi chọn phương án và thứ tự
ghé các ô bằng cách giải bài toán E-GTSP.

| Thành viên | MSSV | Phần phụ trách |
|---|---|---|
| A: Trần Minh Quân | 2670356 | Mô hình E-GTSP, Held–Karp, Noon–Bean |
| B: Lương Ngọc Trung | 2313668 | Phân rã boustrophedon |
| C: Nguyễn Trung Kiên | 2670314 | Hướng quét, zig-zag, ma trận chi phí |
| D: Vũ Nguyễn Mai Linh | 2670319 | Heuristic, số đo, thực nghiệm |

## Chạy nhanh

Cần Git và [uv](https://docs.astral.sh/uv/getting-started/installation/). uv tự tải Python phù hợp (>= 3.11) nếu máy chưa có.

```bash
git clone https://github.com/quanndc/GTNC_Topic5.git
```

```bash
cd GTNC_Topic5
```

```bash
uv sync
```

Chạy toàn bộ test (khoảng 5 giây). Kết quả đúng là `Ran 61 tests` và `OK`:

```bash
uv run python -m unittest discover -s tests
```

Vẽ đường bay hoàn chỉnh trên một đa giác mẫu, rồi mở `report/figures/tour.png` để xem:

```bash
uv run python scripts/demo_sweep.py data/eth/epfl.json
```

Mọi lệnh trong README chạy từ thư mục gốc của repo.

### Không dùng uv

Cần sẵn Python >= 3.11 (kiểm tra bằng `python3 --version`). Trên macOS / Linux:

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -e .
```

Trên Windows, thay lệnh kích hoạt bằng `.venv\Scripts\activate`. Sau đó bỏ `uv run` ở đầu các lệnh
còn lại, ví dụ `python -m unittest discover -s tests`.

## Tái tạo kết quả

Các script ghi đè lên file cũ trong `results/` và `report/figures/`; dùng `git diff` để so với bản đã nộp.
Thời gian chạy đo trên máy Mac chip Apple.

| Lệnh | Kết quả | Dùng trong báo cáo | Thời gian | Người |
|---|---|---|---|---|
| `uv run python scripts/optimality_gap.py` | `results/optimality_gap_fake.csv` | Thời gian Held–Karp và gap trên dữ liệu giả | ~5 giây | A |
| `uv run python scripts/decomposition_demo.py` | `results/decomposition_demo.gif`, `.pdf` | Hình phân rã; ảnh động cho video | ~10 giây | B |
| `uv run python scripts/decompose_scaling.py` | `results/decompose_scaling.*`, `results/decompose_profile.txt` | Thời gian phân rã | ~20 giây | B |
| `uv run python scripts/demo_sweep.py` | `report/figures/{sweep_patterns,visibility,tour}.png` | Hình hướng quét, đồ thị nhìn thấy, đường bay | ~5 giây | C |
| `uv run python scripts/ablation_sweep.py` | `results/ablation_sweep.csv`, `results/ablation_sweep_summary.csv` | Ablation tập hướng quét | ~45 giây | C |
| `uv run python scripts/experiments_d.py` | `results/d_*.csv`, `results/d_scaling.png` | Gap trên đa giác thật, scaling, ablation local search, số đo đường bay | ~30 phút | D |

`experiments_d.py` có thể chạy riêng từng phần: thêm `gap`, `scaling`, `ablation` hoặc `metrics` vào cuối lệnh.

Seed cố định trong script. Các cột thời gian chạy vẫn thay đổi theo máy.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `src/ccpp/` | Mã nguồn thuật toán |
| `tests/` | Unit test, mỗi phần một file (`test_part_a.py` … `test_part_d.py`) |
| `scripts/` | Script thực nghiệm và vẽ hình |
| `data/` | Đa giác đầu vào |
| `results/` | Bảng số liệu, đồ thị, ảnh động |
| `report/` | Báo cáo (`main.tex`) và slide (`slides.tex`) |
| `notes/`, `docs/` | Ghi chú đọc tài liệu, kịch bản video |

## Định nghĩa bài toán (đầy đủ ở `report/sections/problem.tex`)

- **Vào:** đa giác `P` có lỗ `H1..Hh` (tổng `n` đỉnh), bề rộng vệt quét `w`.
- **Phân rã:** `P \ ∪Hi` thành các ô đơn `C1..Cm`.
- **Đỉnh:** mỗi ô `Ci` có tập phương án quét `Vi`; `V = ∪Vi`, các `Vi` rời nhau.
- **Chi phí:** `c(p)` là chi phí quét trong ô; `d(p, q)` là đường ngắn nhất trong `P \ ∪Hi`
  từ điểm ra của `p` đến điểm vào của `q`.
- **Ra:** chu trình chọn đúng một `p ∈ Vi` cho mỗi `i`, cực tiểu `Σ c(p) + Σ d(p, q)` (E-GTSP).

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

## Báo cáo và slide

Theo template HCMUT (`report/hcmut.sty`). Phải dùng **pdfLaTeX**; XeLaTeX và LuaLaTeX làm sai font tiếng Việt.
Chạy 2 lần để có mục lục và số trang:

```bash
cd report && pdflatex main.tex && pdflatex main.tex
```

```bash
cd report && pdflatex slides.tex && pdflatex slides.tex
```

Báo cáo và slide lấy hình từ `results/`, nên giữ nguyên cấu trúc thư mục. Trên Overleaf, đặt Compiler là
pdfLaTeX và Main document là `main.tex` hoặc `slides.tex`.

## Quy ước

1. Ngôn ngữ Python.
2. Chi phí là **thời gian bay** (`v_max = 3`, `a_max = 1`, dừng ở mỗi waypoint); độ dài báo cáo riêng.
3. Tour là chu trình kín, không có điểm xuất phát / về cố định.
4. Mọi solver nhận `GTSPInstance` và trả `Solution`.
5. `noon_bean` trả về `(ma_trận, M)`.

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
