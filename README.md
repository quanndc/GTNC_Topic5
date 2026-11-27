# CCPP: Boustrophedon decomposition & GTSP (Chủ đề 5)

## Định nghĩa bài toán (bản nháp, A hoàn thiện)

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
| `decompose`, `random_polygon` | `src/ccpp/decompose.py` | B |
| `min_width`, `sweep_patterns`, `cost_matrix` | `src/ccpp/sweep.py` | C |
| `solve_held_karp`, `noon_bean` | `src/ccpp/solve_exact.py` | A |
| `solve_tsp_2opt`, `solve_gtsp` | `src/ccpp/solve_heuristic.py` | D |
| `evaluate` | `src/ccpp/metrics.py` | D |

Dùng chung (đã viết): `types.py`, `cost.py`, `io.py`, `fake.py`.

## Dữ liệu giả cho A và D

```python
from ccpp.fake import fake_instance

cells, instance = fake_instance(n_cells=8, seed=0)
```

## Quyết định tạm, cả nhóm cần xác nhận

1. Ngôn ngữ Python.
2. Chi phí là **thời gian bay** (`v_max = 3`, `a_max = 1`, dừng ở mỗi waypoint); độ dài báo cáo riêng.
3. Tour là chu trình kín, không có điểm xuất phát / về cố định.
4. Mọi solver nhận `GTSPInstance` và trả `Solution`.

## Tham khảo

- Choset, *Coverage of known spaces: the boustrophedon cellular decomposition*, Autonomous Robots 2000.
- Bähnemann et al., FSR 2019, arXiv:1907.09224.
- https://github.com/ethz-asl/polygon_coverage_planning (GPL-3.0: chỉ đối chiếu ý tưởng, không chép mã).
