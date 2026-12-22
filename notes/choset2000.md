# Ghi chú: Choset 2000, boustrophedon cellular decomposition (vai B)

> Ghi chú viết theo hiểu biết chung về phương pháp, **chưa đối chiếu lại với bản paper**.
> Đọc paper và sửa trước khi trích dẫn.

H. Choset, *Coverage of known spaces: the boustrophedon cellular decomposition*, Autonomous Robots, 2000.

## Ý chính
- Exact cellular decomposition: vùng tự do = hợp các ô không chồng nhau; phủ từng ô bằng đường zig-zag
  ("boustrophedon" = đường cày của bò) thì phủ cả vùng.
- Cải tiến phân rã hình thang: gộp các hình thang mà đường quét đi qua không đổi liên thông, nên ít ô hơn.
- Đường quét đứng; chỉ tại đỉnh làm đổi liên thông mới đóng/mở ô:
  - **IN**: một khoảng tách thành hai (gặp mép trái vật cản): đóng 1 ô, mở 2 ô.
  - **OUT**: hai khoảng nhập thành một (rời vật cản): đóng 2 ô, mở 1 ô.
  - Đỉnh giữa (MIDDLE/floor/ceiling): chỉ thêm đỉnh vào biên ô.
- Các ô tạo thành đồ thị kề; paper duyệt đồ thị này để chọn thứ tự. Nhóm mình thay bước đó bằng E-GTSP.

## Bản cài của nhóm khác gì
- Không phân loại đỉnh theo IN/OUT/MIDDLE mà so khớp khoảng trước/sau sự kiện (một-một thì kéo dài ô).
  Cách này xử lý được nhiều đỉnh trùng x và cạnh đứng mà không cần giả thiết vị trí tổng quát.
- Danh sách cạnh là `list` + `bisect` thay cho cây cân bằng.
