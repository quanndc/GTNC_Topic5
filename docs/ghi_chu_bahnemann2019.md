# Ghi chú Bähnemann et al. 2019: sinh sweep pattern và chọn hướng quét

Nguồn: arXiv:1907.09224, mục 3–5. Diễn đạt lại; hãy mở bài gốc đối chiếu trước khi trích dẫn.

## Cách sinh pattern (mục 3.1)

1. Chỉ quét một ô theo hướng mà ô **đơn điệu**: mọi đường quét cắt ô thành một đoạn liền.
2. Hướng quét chỉ lấy song song với các **cạnh** của ô (đủ để tối thiểu số lượt).
3. Lượt đầu đi qua đỉnh thấp nhất, rồi dời dần một vệt quét tới đỉnh cao nhất.
4. Mỗi hướng cho **4 pattern**: bắt đầu theo chiều kim đồng hồ / ngược chiều × đi từ dưới lên / từ trên xuống.
5. Nối hai lượt bằng đường ngắn nhất trên visibility graph rút gọn (chỉ đỉnh lõm của biên và đỉnh lồi của lỗ), tìm bằng A*.

## Chọn hướng phân rã (mục 3.2)

Thử phân rã theo mọi hướng cạnh, giữ hướng có **tổng bề cao các ô** nhỏ nhất (ít lượt quét hơn).
Phần này thuộc B.

## Đồ thị và chi phí (mục 4)

- Mỗi ô là một cụm, mỗi pattern là một đỉnh. Cung i→j = đường nối từ điểm ra của i tới điểm vào của j + thời gian quét j, nên ma trận bất đối xứng.
- Thời gian mỗi đoạn theo mô hình tăng – giảm tốc, dừng ở mỗi đỉnh.
- Tỉa pattern i nếu đi từ đầu i sang đầu j, quét j, rồi về cuối i vẫn rẻ hơn quét i.

## Kết quả cần nhớ (mục 5)

- 320 bản đồ tổng hợp 1 ha, 0–15 vật cản; rẻ hơn planner một hướng tới 14%.
- BCD tốt hơn phân rã hình thang tới 29%.
- Lời giải chính xác không xong trong 200 s khi có hơn 20 đỉnh lỗ; heuristic xong trong 65 s.

## Ta làm khác ở đâu

| | Bài báo | Bản của nhóm | Lý do |
|---|---|---|---|
| Lượt đầu | qua đỉnh thấp nhất | cách biên nửa vệt | không phí nửa vệt quét |
| Khoảng cách lượt | bằng vệt quét | chia đều, ≤ vệt quét | lượt cuối không bị lệch |
| Nối hai lượt | visibility graph | bám biên ô rồi kéo căng | rẻ hơn, chắc chắn ở trong ô |
| Nối hai ô | A* | Floyd–Warshall một lần | cần mọi cặp pattern |
| Tỉa pattern | có | chưa cài | để mở rộng |
