# Kịch bản video vai B (khoảng 5 phút, ghi tên "Trung" trên màn hình)

| Thời lượng | Hình | Nói gì |
|---|---|---|
| 0:30 | Đa giác có lỗ | Vì sao phải phân rã: zig-zag chỉ quét tốt một ô không có lỗ |
| 1:00 | `results/decomposition_demo.gif` | Đường quét đỏ; ô đóng/mở khi khoảng tách, nhập, xuất hiện, biến mất |
| 1:00 | `decompose.py` | Sự kiện, danh sách cạnh L, quy tắc chẵn–lẻ, so khớp một-một |
| 1:00 | Mục Tính đúng | Bất biến: mỗi khoảng thuộc đúng một ô mở; ô đơn điệu theo x; m ≤ 3n/2; lỗ lồi: 3h+1 |
| 0:45 | Mục Độ phức tạp | O(n log n) phép so sánh; `list` chèn O(n) nên xấu nhất O(n²) |
| 0:45 | `decompose_scaling.png` | Độ dốc 1,11 so với n log n; theo h gần như phẳng; chạy test |

Demo tại chỗ (PowerShell):

```powershell
$env:PYTHONPATH="src"; .venv\Scripts\python scripts\decomposition_demo.py
```

Cần tự trả lời được: tại sao không đưa cạnh đứng vào L? Hai lỗ cùng x thì sao? Vì sao ô không lồi?
