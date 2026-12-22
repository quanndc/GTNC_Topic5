# Ghi chú: phân rã boustrophedon (vai B)

Nguồn đã đọc: H. Choset, P. Pignon, *Coverage path planning: the boustrophedon cellular decomposition*,
FSR 1997 ([PDF của CMU](https://publications.ri.cmu.edu/storage/publications/pub_files/pub1/choset_howie_1997_5/choset_howie_1997_5.pdf)).
Đề bài dẫn bản tạp chí (Choset, *Autonomous Robots* 9, 2000, DOI 10.1023/A:1008958800904) — **chưa đọc bản đó**.

## Ý chính
- Exact cellular decomposition: vùng tự do = hợp các ô không giao nhau; mỗi ô quét zig-zag được,
  nên phủ hết các ô là phủ hết vùng.
- Cải tiến phân rã hình thang (slab method). Đường quét đứng đi từ trái sang phải. Sự kiện là đỉnh:
  - **IN**: liên thông của đường quét tăng: đóng 1 ô, mở 2 ô.
  - **OUT**: liên thông giảm: đóng 2 ô, mở 1 ô.
  - **MIDDLE**: hình thang đóng/mở ô mới; boustrophedon chỉ cập nhật ô hiện tại. Nhờ vậy ít ô hơn,
    ít lượt quét thừa hơn.
- Cài đặt trong paper: tách MIDDLE thành **FLOOR** (đỉnh ở mặt trên vật cản) và **CEILING** (mặt dưới).
  Ô gồm danh sách cạnh sàn, danh sách cạnh trần, danh sách ô kề (xếp ngược chiều kim đồng hồ).
- **Giả thiết vị trí tổng quát:** không có hai IN hoặc hai OUT cùng hoành độ. Đầu vào là đa giác,
  đỉnh cho ngược chiều kim đồng hồ.
- Độ phức tạp: paper chỉ nêu việc sắp xếp sự kiện là O(n log n); không phân tích tổng thể.
- Thứ tự ô: duyệt đồ thị kề kiểu DFS (không tối ưu; paper nhắc TSP là NP-đầy đủ). Nhóm thay bằng E-GTSP.
- Hạn chế paper nêu: sót vùng sát cạnh vật cản tạo góc nhọn với đường quét; hướng quét chưa tối ưu.

## Bản cài của nhóm khác gì
- Không phân loại đỉnh theo IN/OUT/FLOOR/CEILING mà so khớp khoảng trước/sau sự kiện
  (một-một thì kéo dài ô). Xử lý được nhiều đỉnh trùng x và cạnh đứng, **bỏ giả thiết vị trí tổng quát**.
- Đỉnh của lỗ cho theo chiều nào cũng được (dùng quy tắc chẵn–lẻ).
- Danh sách cạnh là `list` + `bisect` thay cho cây cân bằng. Chưa dựng đồ thị kề (GTSP không cần).
